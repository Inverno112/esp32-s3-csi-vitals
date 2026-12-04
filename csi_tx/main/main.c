/*
 * CSI TX (emisor)
 * Envía paquetes ESP-NOW broadcast a una tasa fija en un canal fijo.
 * El RX captura la CSI (Channel State Information) de cada paquete.
 *
 * Probado contra la API de ESP-IDF 5.x / 6.x para ESP32-S3.
 */
#include <string.h>
#include <inttypes.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "esp_err.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "esp_wifi.h"
#include "esp_now.h"
#include "esp_mac.h"
#include "esp_idf_version.h"
#include "nvs_flash.h"

/* ---- Configuración compartida con el RX (deben coincidir) ---- */
#define CSI_CHANNEL   11      /* canal Wi-Fi 2.4 GHz (1..13). Elige uno poco usado */
#define CSI_SEND_HZ   100     /* paquetes por segundo */
static const uint8_t TX_MAC[6] = {0x1a, 0x00, 0x00, 0x00, 0x00, 0x01};
/* -------------------------------------------------------------- */

#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(6, 0, 0)
#define CSI_BW WIFI_BW20
#else
#define CSI_BW WIFI_BW_HT20
#endif

static const char *TAG = "csi_tx";
static const uint8_t BCAST[6] = {0xff, 0xff, 0xff, 0xff, 0xff, 0xff};

typedef struct __attribute__((packed)) {
    uint32_t magic;
    uint32_t seq;
} csi_payload_t;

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
    /* MAC fija para que el RX filtre solo nuestros paquetes */
    ESP_ERROR_CHECK(esp_wifi_set_mac(WIFI_IF_STA, TX_MAC));
    ESP_ERROR_CHECK(esp_wifi_set_protocol(WIFI_IF_STA,
                    WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N));
    ESP_ERROR_CHECK(esp_wifi_set_bandwidth(WIFI_IF_STA, CSI_BW));
    ESP_ERROR_CHECK(esp_wifi_start());
    ESP_ERROR_CHECK(esp_wifi_set_ps(WIFI_PS_NONE));
    ESP_ERROR_CHECK(esp_wifi_set_channel(CSI_CHANNEL, WIFI_SECOND_CHAN_NONE));
}

static void espnow_init(void)
{
    ESP_ERROR_CHECK(esp_now_init());

    esp_now_peer_info_t peer = {0};
    memcpy(peer.peer_addr, BCAST, 6);
    peer.channel = CSI_CHANNEL;
    peer.ifidx = WIFI_IF_STA;
    peer.encrypt = false;
    ESP_ERROR_CHECK(esp_now_add_peer(&peer));

    /* IMPORTANTE: por defecto ESP-NOW va a 1 Mbps (802.11b, DSSS) y esos
     * paquetes no tienen LTF OFDM, así que no generan CSI útil.
     * Forzamos HT20 MCS0 (OFDM). */
#if ESP_IDF_VERSION >= ESP_IDF_VERSION_VAL(5, 4, 0)
    esp_now_rate_config_t rate_cfg = {
        .phymode = WIFI_PHY_MODE_HT20,
        .rate = WIFI_PHY_RATE_MCS0_LGI,
        .ersu = false,
        .dcm = false,
    };
    ESP_ERROR_CHECK(esp_now_set_peer_rate_config(BCAST, &rate_cfg));
#else
    ESP_ERROR_CHECK(esp_wifi_config_espnow_rate(WIFI_IF_STA, WIFI_PHY_RATE_MCS0_LGI));
#endif
}

static void tx_task(void *arg)
{
    csi_payload_t pl = {.magic = 0x43534931 /* "CSI1" */, .seq = 0};
    const TickType_t period = pdMS_TO_TICKS(1000 / CSI_SEND_HZ);
    TickType_t last = xTaskGetTickCount();
    uint32_t fails = 0;

    for (;;) {
        esp_err_t err = esp_now_send(BCAST, (const uint8_t *)&pl, sizeof(pl));
        if (err == ESP_OK) {
            pl.seq++;
        } else {
            fails++;
        }
        if ((pl.seq % (CSI_SEND_HZ * 10)) == 0 && err == ESP_OK) {
            ESP_LOGI(TAG, "enviados=%" PRIu32 " fallos=%" PRIu32, pl.seq, fails);
        }
        vTaskDelayUntil(&last, period > 0 ? period : 1);
    }
}

void app_main(void)
{
    wifi_init();
    espnow_init();

    uint8_t mac[6];
    esp_wifi_get_mac(WIFI_IF_STA, mac);
    ESP_LOGI(TAG, "TX listo. MAC=" MACSTR " canal=%d tasa=%d Hz",
             MAC2STR(mac), CSI_CHANNEL, CSI_SEND_HZ);

    xTaskCreatePinnedToCore(tx_task, "csi_tx", 4096, NULL, 5, NULL, 1);
}
