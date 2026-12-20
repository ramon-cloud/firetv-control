# Fire TV Control

Home-Assistant-Integration zur Steuerung von Amazon Fire TV Geräten über ADB
(Android Debug Bridge) – ohne Add-on, ohne MQTT, rein lokal.

**Autor:** Ramon Pfeiffer · **Repo:** https://gitlab.ramon-pfeiffer.de/ramon/firetv-control

## Funktionen

- **Media Player** (an/aus, App-Auswahl, Play/Pause, Lautstärke)
- **Fernbedienung** (`remote.send_command` mit allen Tasten)
- **Automatisches Ausschalten** als Schalter (an/aus)
- **Timeouts** als Zahlen: Standby und Bildschirm-Aus in Minuten (0 = nie)
- **Start-App** und **Sender** als Auswahl-Entitäten
- **Sensoren**: aktuelle App, Wiedergabe, Zustand, Modell
- **Entwicklermodus sichern** als Schalter: schaltet ADB-Debugging und die
  Entwickleroptionen nach jedem Neustart des Fire TV automatisch wieder ein
- **Buttons**: Startseite, Bildschirmschoner, Screenshot, Entwicklermodus wiederherstellen
- **Sensoren** zusätzlich: Entwicklermodus (An/Aus)
- **Services**: `send_key`, `launch_app`, `launch_uri`, `select_channel`,
  `set_auto_off`, `screenshot`, `shell`, `restore_developer_mode`
- **Update-Entität** über GitLab-Releases

## Voraussetzungen

1. Fire TV im gleichen Netz wie Home Assistant (am besten feste IP / DHCP-Reservierung).
2. **ADB-Debugging aktivieren**: Einstellungen → My Fire TV → Info →
   siebenmal auf „Build" tippen → zurück → Entwickleroptionen → **ADB-Debugging an**.
3. Beim ersten Verbinden erscheint am TV ein Dialog „Debugging zulassen?" –
   mit **Zulassen** bestätigen (Haken „Immer zulassen" empfohlen).

## Installation

### Variante A – HACS (benutzerdefiniertes Repository)

1. HACS → Integrationen → Drei-Punkte-Menü → **Benutzerdefinierte Repositories**.
2. URL `https://gitlab.ramon-pfeiffer.de/ramon/firetv-control` eintragen,
   Kategorie **Integration**.
3. Integration suchen, installieren, Home Assistant neu starten.

> Hinweis: HACS und der neue Marketplace (HA 2026.12) validieren nur
> GitHub-Repositories. Deshalb liegt ein Spiegel unter
> **https://github.com/ramon-cloud/firetv-control** (mit Releases v0.1.1–v0.1.3).
> Dort als benutzerdefiniertes Repository eintragen, wenn die GitLab-URL
> abgelehnt wird – oder Variante B/C nutzen.

### Variante B – manuell

```bash
cd /config
curl -L -o firetv-control.tar.gz \
  "https://gitlab.ramon-pfeiffer.de/api/v4/projects/ramon%2Ffiretv-control/repository/archive.tar.gz?sha=main"
tar -xzf firetv-control.tar.gz
mkdir -p custom_components
rm -rf custom_components/firetv_control
cp -r firetv-control-main/custom_components/firetv_control custom_components/
```

Danach Home Assistant neu starten.

### Variante C – Update-Entität

Nach der Erstinstallation prüft die Entität **Update → Fire TV Control** selbst
GitLab-Releases und installiert neue Versionen (Neustart erforderlich).

## Einrichtung

Einstellungen → Geräte & Dienste → **Integration hinzufügen** → *Fire TV Control*:

| Feld | Bedeutung |
|---|---|
| IP-Adresse | z. B. `192.168.10.154` |
| ADB-Port | Standard `5555` |
| Name | Anzeigename, z. B. `Fire TV WZ` |
| ADB-Key | Pfad zum Key, Standard `/config/firetv_control/adbkey` |

Der Key wird beim ersten Start automatisch erzeugt. Wird ein bereits am TV
autorisierter Key hinterlegt, entfällt der Bestätigungsdialog.

## Optionen

| Option | Bedeutung |
|---|---|
| Aktualisierungsintervall | Polling in Sekunden (5–600, Standard 30) |
| Apps | `Name=package` je Zeile |
| Sender | `Name=package` oder `Name=package|https://deep.link` je Zeile |

Beispiel:

```text
# Apps
Netflix=com.netflix.ninja
Prime Video=com.amazon.avod
YouTube=com.amazon.firetv.youtube
Waipu TV=de.exaring.waipu.firetv.live

# Sender
ZDF=com.zdf.android.mediathek
ARD=de.swr.ard.avp.mobile.android.amazon
Arte=tv.arte.plus7
```

## Services

```yaml
action: firetv_control.send_key
target:
  entity_id: remote.fire_tv_wz_fernbedienung
data:
  key: home          # home, back, up, down, left, right, select, play_pause,
                     # stop, next, previous, rewind, fast_forward,
                     # volume_up, volume_down, mute, power, wake, sleep,
                     # menu, info, search, settings oder eine Zahl
```

```yaml
action: firetv_control.select_channel
target:
  entity_id: select.fire_tv_wz_sender
data:
  channel: ZDF
```

```yaml
action: firetv_control.set_auto_off
target:
  entity_id: switch.fire_tv_wz_automatisches_ausschalten
data:
  minutes: 0            # 0 = nie
```

```yaml
action: firetv_control.launch_uri
target:
  entity_id: media_player.fire_tv_wz
data:
  uri: https://www.zdf.de/live-tv
```

## Entitäten (Beispiel „Fire TV WZ")

| Entität | Typ |
|---|---|
| `media_player.fire_tv_wz` | Media Player |
| `remote.fire_tv_wz_fernbedienung` | Fernbedienung |
| `switch.fire_tv_wz_automatisches_ausschalten` | Schalter |
| `number.fire_tv_wz_auto_off_timeout` | Zahl (min) |
| `number.fire_tv_wz_bildschirm_aus_nach` | Zahl (min) |
| `select.fire_tv_wz_start_app` | Auswahl |
| `select.fire_tv_wz_sender` | Auswahl |
| `sensor.fire_tv_wz_aktuelle_app` | Sensor |
| `sensor.fire_tv_wz_wiedergabe` | Sensor |
| `sensor.fire_tv_wz_zustand` | Sensor |
| `sensor.fire_tv_wz_modell` | Sensor |
| `button.fire_tv_wz_startseite` | Button |
| `button.fire_tv_wz_bildschirmschoner` | Button |
| `button.fire_tv_wz_screenshot` | Button |
| `button.fire_tv_wz_entwicklermodus_wiederherstellen` | Button |
| `switch.fire_tv_wz_entwicklermodus_sichern` | Schalter |
| `sensor.fire_tv_wz_entwicklermodus` | Sensor |
| `update.fire_tv_wz_integration` | Update |

## Entwicklermodus nach Neustart sichern

Fire OS schaltet das **ADB-Debugging** (`global adb_enabled`) bei jedem Neustart
aus; die Entwickleroptionen im Menü bleiben sichtbar. Der Schalter
**Entwicklermodus sichern** (Option „Entwicklermodus nach Neustart automatisch
wieder einschalten", Standard an) überwacht den Boot-Zähler und stellt nach
einem Neustart folgendes wieder her:

- `settings put global adb_enabled 1`
- `settings put global development_settings_enabled 1`
- `settings put global adb_wifi_enabled 1`
- `setprop persist.sys.adb.enable y`

Grenze: Das klappt, solange ADB nach dem Start erreichbar ist (die
Fire-TV-Einstellung „ADB-Debugging" ist beim Booten meist kurz aktiv bzw. der
Key bleibt autorisiert). Ist ADB nach einem Neustart komplett aus, einmal die
TV-Einstellungen öffnen oder den Button **Entwicklermodus wiederherstellen**
drücken, sobald die Verbindung steht.

```yaml
action: firetv_control.restore_developer_mode
target:
  entity_id: switch.fire_tv_wz_entwicklermodus_sichern
# Ergebnis: enabled (true/false), settings, props
```

## Hinweise & Grenzen

- **Screenshots** sind bei DRM-Inhalten (Netflix, Prime Video, Disney+) schwarz –
  das ist eine Einschränkung von Android, kein Fehler der Integration.
- **Sender** sind App-Starts bzw. Deep-Links. Fire TV hat keinen klassischen
  Tuner-Kanalwechsel; Waipu/ZDF/ARD werden als App gestartet.
- Die Timeout-Werte sind Android-Settings (`screen_off_timeout`, `sleep_timeout`).
  Nach einem Fire-OS-Update können sie zurückgesetzt werden.
- Lautstärke wird über Tastendrücke gesteuert (kein absoluter Pegel).
- Bei aktivem ADB-Debugging ist das Gerät im LAN ansprechbar – nur in
  vertrauenswürdigen Netzen verwenden.

## Fehlersuche

| Problem | Lösung |
|---|---|
| `cannot_connect` | IP prüfen, ADB-Debugging an, Port 5555 offen (`nc -z IP 5555`) |
| `auth` | Dialog am TV bestätigen; ggf. Key löschen und neu verbinden |
| Entitäten „nicht verfügbar" | Fire TV schläft oder WLAN getrennt – Integration verbindet automatisch neu |
| App startet nicht | Paketname prüfen: `firetv_control.shell` mit `pm list packages -3` |

## Lizenz

MIT – siehe [LICENSE](LICENSE).
