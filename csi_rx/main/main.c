/*
 * CSI RX (receptor)
 * Escucha en modo promiscuo en el canal fijo, captura la CSI de los paquetes
 * que vienen del TX (filtrando por MAC) y la imprime por el puerto serie:
 *
 *   CSI_DATA,<n>,<rssi>,<rate>,<sig_mode>,<mcs>,<cwb>,<noise>,<timestamp_us>,<rx_seq>,<len>,[i0 r0 i1 r1 ...]
 *
 * Cada subportadora son 2 bytes con signo: parte imaginaria y parte real.
 */
#include <stdio.h>
#include <string.h>
#include <inttypes.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/queue.h"
#include "esp_log.h"
#include "esp_err.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "esp_wifi.h"
#include "esp_mac.h"
#include "esp_idf_version.h"
#include "nvs_flash.h"

/* ---- Configuración compartida con el TX (deben coincidir) ---- */
#define CSI_CHANNEL   11
static const uint8_t TX_MAC[6] = {0x1a, 0x00, 0x00, 0x00, 0x00, 0x01};
/* -------------------------------------------------------------- */

#define CSI_MAX_LEN   128   /* LLTF: 64 subportadoras x 2 bytes */
#define CSI_QUEUE_LEN 64

#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(6, 0, 0)
#define CSI_BW WIFI_BW20
#else
#define CSI_BW WIFI_BW_HT20
#endif

static const char *TAG = "csi_rx";

typedef struct {
    int8_t   rssi;
    uint8_t  rate;
    uint8_t  sig_mode;
    uint8_t  mcs;
    uint8_t  cwb;
    int8_t   noise;
    uint16_t rx_seq;
    uint32_t ts;
    uint16_t len;
    int8_t   buf[CSI_MAX_LEN];
} csi_pkt_t;

static QueueHandle_t s_csi_q;
static volatile uint32_t s_dropped;

/* Corre en la tarea del driver Wi-Fi: hacer lo mínimo y salir. */
static void csi_rx_cb(void *ctx, wifi_csi_info_t *info)
{
    if (!info || !info->buf || info->len == 0) {
        return;
    }
    if (memcmp(info->mac, TX_MAC, 6) != 0) {
        return;
    }

    csi_pkt_t p;
    p.rssi     = info->rx_ctrl.rssi;
    p.rate     = info->rx_ctrl.rate;
    p.sig_mode = info->rx_ctrl.sig_mode;
    p.mcs      = info->rx_ctrl.mcs;
    p.cwb      = info->rx_ctrl.cwb;
    p.noise    = info->rx_ctrl.noise_floor;
    p.ts       = info->rx_ctrl.timestamp;
    p.rx_seq   = info->rx_seq;
    p.len      = info->len > CSI_MAX_LEN ? CSI_MAX_LEN : info->len;
    memcpy(p.buf, info->buf, p.len);

    if (xQueueSend(s_csi_q, &p, 0) != pdTRUE) {
        s_dropped++;
    }
}

/* Conversión rápida de entero a texto (printf por cada valor es lento). */
static inline char *put_int(char *o, int v)
{
    if (v < 0) {
        *o++ = '-';
        v = -v;
    }
    if (v >= 100) {
        *o++ = '0' + v / 100;
        v %= 100;
        *o++ = '0' + v / 10;
        *o++ = '0' + v % 10;
    } else if (v >= 10) {
        *o++ = '0' + v / 10;
        *o++ = '0' + v % 10;
    } else {
        *o++ = '0' + v;
    }
    return o;
}

static void print_task(void *arg)
{
    static char line[96 + CSI_MAX_LEN * 5];
    csi_pkt_t p;
    uint32_t n = 0;

    for (;;) {
        if (xQueueReceive(s_csi_q, &p, portMAX_DELAY) != pdTRUE) {
            continue;
        }
        int h = snprintf(line, 96,
                         "CSI_DATA,%" PRIu32 ",%d,%u,%u,%u,%u,%d,%" PRIu32 ",%u,%u,[",
                         n++, p.rssi, p.rate, p.sig_mode, p.mcs, p.cwb, p.noise,
                         p.ts, p.rx_seq, p.len);
        char *o = line + h;
        for (int i = 0; i < p.len; i++) {
            o = put_int(o, p.buf[i]);
            *o++ = (i + 1 < p.len) ? ' ' : ']';
        }
        *o++ = '\n';
        fwrite(line, 1, o - line, stdout);

        if ((n % 1000) == 0 && s_dropped) {
            ESP_LOGW(TAG, "paquetes descartados por cola llena: %" PRIu32, s_dropped);
        }
    }
}

static void wifi_init(void)
{
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);

    ESP_ERROR_CHECK(esp_netif_init());
    ESP_ERROR_CHECK(esp_event_loop_create_default());

    wifi_init_config_t cfg = WIFI_INIT_CONFIG_DEFAULT();
    ESP_ERROR_CHECK(esp_wifi_init(&cfg));
    ESP_ERROR_CHECK(esp_wifi_set_storage(WIFI_STORAGE_RAM));
    ESP_ERROR_CHECK(esp_wifi_set_mode(WIFI_MODE_STA));
    ESP_ERROR_CHECK(esp_wifi_set_protocol(WIFI_IF_STA,
                    WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N));
    ESP_ERROR_CHECK(esp_wifi_set_bandwidth(WIFI_IF_STA, CSI_BW));
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));
    ESP_ERROR_CHECK(esp_wifi_set_channel(CSI_CHANNEL, WIFI_SECOND_CHAN_NONE));
    ESP_ERROR_CHECK(esp_wifi_set_promiscuous(true));
}

static void csi_init(void)
{
    /* Solo L-LTF (64 subportadoras). Es lo más estable en ESP32-S3 y
     * mantiene la línea serie dentro del ancho de banda de 921600 baudios. */
    wifi_csi_config_t csi_cfg = {
        .lltf_en           = true,
        .htltf_en          = false,
        .stbc_htltf2_en    = false,
        .ltf_merge_en      = true,
        .channel_filter_en = false,
        .manu_scale        = false,
        .shift             = 0,
    };
    ESP_ERROR_CHECK(esp_wifi_set_csi_config(&csi_cfg));
    ESP_ERROR_CHECK(esp_wifi_set_csi_rx_cb(csi_rx_cb, NULL));
    ESP_ERROR_CHECK(esp_wifi_set_csi(true));
}

void app_main(void)
{
    s_csi_q = xQueueCreate(CSI_QUEUE_LEN, sizeof(csi_pkt_t));
    configASSERT(s_csi_q);

    wifi_init();
    csi_init();

    ESP_LOGI(TAG, "RX listo. Canal=%d, filtrando MAC " MACSTR,
             CSI_CHANNEL, MAC2STR(TX_MAC));

    xTaskCreatePinnedToCore(print_task, "csi_print", 4096, NULL, 4, NULL, 1);
}
