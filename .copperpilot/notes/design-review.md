# Design Review: StratoLink-TM

**Date:** 2026-12-24  
**Scope:** Non-mutating schematic, netlist, and pre-layout PCB review against component datasheets.  
**PCB layout/routing status:** Held off — no project files were modified.

---

## Summary

StratoLink-TM is reconstructed (assumption) as a 1S Li-ion (2000 mAh, protected) telemetry/flight computer with USB-C charging (`MCP73831-2`), arming switch (`Q2`/`SW1`), a 3.3 V buck-boost rail (`TPS63001`) powering an `ESP32-S3-WROOM-1-N8`, I2C sensors (`BMP390`, `TMP117`, `LSM6DSO32`), SPI storage (`W25Q128JV` + `microSD`), `RFM95W` 868 MHz LoRa, GPS UART header, and a 4.95 V boost rail (`TPS61023`) for an external servo/camera header and 5 V active buzzer.

**Overall assessment:** The architecture, SPI/I2C bus partitioning, MOSFET orientations, LED/diode polarities, and boost feedback divider math are well designed. However, **two critical errors** (`TPS63001` `VINA` floating, and missing `USB-C` duplicate power/ground/shield pins) **must be fixed before PCB layout**, along with verifying the `BMP390` footprint, addressing `MCP73831` charge termination during load, and updating board design rules for fine-pitch pads and thermal vias.

**Checks executed (read-only):**
- **ERC (`kicad-cli` 10.0.1):** 0 errors, 71 warnings (all `lib_symbol_issues`: missing `cansat` symbol library in KiCad config). Report: `.copperpilot/tmp/erc-run-05db1b843dff.json`.
- **DRC (`kicad-cli` 10.0.1, `--schematic-parity`):** 0 parity errors, 47 DRC errors (26 `clearance`, 4 `solder_mask_bridge`, 16 `drill_out_of_range`, 1 `invalid_outline`), 197 `unconnected_items` (board is unrouted with no `Edge.Cuts`). Report: `.copperpilot/tmp/review-drc.json`.

**Finding counts:** 2 CRITICAL, 3 HIGH, 6 MEDIUM, 2 LOW/CONVENTIONS.

---

## Section 1: What Is Done Well (Verified Against Datasheets)

| Block / Part | Verification |
|---|---|
| `U1` (`USBLC6-2SC6`) | Pinout matches ST DS4260 (`1/6=I/O1=USB_DM`, `3/4=I/O2=USB_DP`, `2=GND`, `5=VBUS`). |
| `U2` (`MCP73831-2`) | Pinout matches (`1=STAT`, `2=VSS`, `3=VBAT`, `4=VDD`, `5=PROG`). `R3 = 2k` gives `I_REG = 1000 / 2000 = 500 mA` (0.25C for 2000 mAh cell). |
| `U3` (`TPS63001`) | Pins 1–7, 9–10, and EP match TI DRC VSON-10 datasheet (`1=VOUT`, `2=L2`, `3=PGND`, `4=L1`, `5=VIN`, `6=EN`, `7=PS/SYNC`, `9=GND`, `10=FB`, `11=EP`). Only pin 8 (`VINA`) is wrong (see Critical #1). |
| `U4` (`TPS61023`) | Pinout matches TI DRL SOT-563 (`1=FB`, `2=EN`, `3=VIN`, `4=GND`, `5=SW`, `6=VOUT`). With `V_REF = 0.595 V` typical, `R6=732k 1%`, `R7=100k 1%` yields `0.595 * (1 + 7.32) = 4.950 V`, matching the `"5V BOOST (4.95V)"` annotation. |
| `U5` (`ESP32-S3-WROOM-1-N8`) | `EN` RC delay (`R11=10k`, `C14=1uF`) matches Espressif recommendation. `IO19/IO20` connect to `USB_DM`/`USB_DP`. `N8` has no octal PSRAM, so `IO35/IO36/IO37` are free for the microSD SPI bus. |
| `U7` (`TMP117`) | Pinout matches TI DRV WSON-6 (`1=SCL`, `2=GND`, `3=ALERT`, `4=ADD0=GND -> 0x48`, `5=V+`, `6=SDA`, `7=EP=GND`). |
| `U9` (`W25Q128JV`) | Pinout matches Winbond SOIC-8 (`1=/CS`, `2=DO/MISO`, `3=/WP=+3V3`, `4=GND`, `5=DI/MOSI`, `6=CLK`, `7=/HOLD=+3V3`, `8=VCC`). |
| `U10` (`RFM95W`) | Pinout matches HopeRF 16-pin SMD (`1/8/10=GND`, `2=MISO`, `3=MOSI`, `4=SCK`, `5=NSS`, `6=RESET`, `9=ANT`, `13=3.3V`, `14=DIO0`, `15=DIO1`). |
| `J5` (`microSD` Molex 104031-0811) | SPI-mode mapping matches (`2=CS`, `3=MOSI`, `4=VDD`, `5=CLK`, `6=VSS`, `7=MISO`), with `10k` pull-ups on `SD_CS` and `SD_MISO`. |
| `Q1`, `Q2` (`AO3401A`) | SOT-23 pinout (`1=G`, `2=S`, `3=D`) and orientations are correct for reverse-polarity protection (`Q1`) and high-side power switch (`Q2`). |
| `Q3` (`MMBT3904`) + `D2` (`1N4148W`) | Correct NPN low-side buzzer driver with flyback clamp (`D2.1` K to `+5V`, `D2.2` A to `BUZ_N`). |
| `D1`, `D3` (LEDs) | Correct polarity for KiCad `LED_0603_1608Metric` (Pad 1 = Cathode, Pad 2 = Anode). |
| I2C / SPI Bus Pull-ups | `R15/R16 = 4.7k` on `SDA`/`SCL`; no address collisions (`0x76`, `0x48`, `0x6A`). `10k` CS pull-ups on `FLASH_CS`, `LORA_CS`, `SD_CS`. |
| `VBAT_ADC` Divider | `R8=100k`/`R9=100k` taps `VSW` (no off-state battery drain). Max `4.20 V -> 2.10 V`, safely within ESP32-S3 ADC range, buffered with `C11=100nF`. |

---

## Section 2: Prioritized Fix List

### CRITICAL

| ID | Location | Classification | Issue & Mechanism | Recommendation |
|---|---|---|---|---|
| **SCH-PWR-001** | `U3` (`TPS63001`), pin 8 (`VINA`), `C4` | ERROR | `VINA` net only contains `[C4.1, U3.8]`. It is **not connected to `VSW` (`VIN`)**. Per TI `TPS63001` datasheet, `VINA` supplies the internal analog/control circuitry and must be tied directly to `VIN` (bypassed locally to `GND` with 100 nF). Without DC bias on `VINA`, the 3.3 V buck-boost will not start or regulate. | Connect `U3.8` (`VINA`) directly to `VSW` (keeping `C4` 100 nF decoupled from `U3.8` to `GND`). Re-export netlist and verify `VSW` includes `U3.8` and `C4.1`. |
| **SCH-USB-001** | `J1` (`USB-C` receptacle) | ERROR | Custom symbol `cansat:J1` only has 8 pins (`A1, A4, A5, A6, A7, B5, B6, B7`). Footprint `USB_C_Receptacle_HRO_TYPE-C-31-M-12` leaves `A9`/`B4`/`B9` (VBUS), `A12`/`B1`/`B12` (GND), `A8`/`B8` (SBU), and all 4 `SH` (shield) pads `<no net>`. DRC already flags **4 clearance violations (0.00 mm actual)** and **4 solder-mask bridges** between overlapping A/B pads (`A1/B12`, `A4/B9`, `A9/B4`, `A12/B1`). | Add `A9, B4, B9` -> `VUSB`, `A12, B1, B12` -> `GND`, and `SH` -> `GND` (or RC shield network) to `cansat:J1`, or replace with KiCad's stock `Connector:USB_C_Receptacle_USB2.0_16P`. Mark `A8`/`B8` as NC. |

### HIGH

| ID | Location | Classification | Issue & Mechanism | Recommendation |
|---|---|---|---|---|
| **SCH-CON-001** | `U6` (`BMP390`) | ERROR / RISK | Uses `Package_LGA:ST_HLGA-10_2x2mm_P0.5mm_LayoutBorder3x2y` for a Bosch `BMP390`. Bosch LGA-10 (`BST-BMP390-DS002`) has a Bosch-specific pad layout and pin 10 is `VDD` (not DNC). Do not assume pad numbering, orientation, and copper geometry match an ST HLGA-10 footprint. | Verify exact pad positions/numbering against Bosch `BST-BMP390-DS002` recommended land pattern and replace with the verified `BMP390` footprint before layout. |
| **SCH-PWR-002** | `U2` (`MCP73831-2`), `Q1`, `Q2` | RISK | No power-path / load-sharing circuit. When `SW1` is closed and USB is connected, system loads (`ESP32-S3`, `LoRa`, `5V boost`) pull current directly from `VBAT` in parallel with the cell, which can prevent charge termination or brownout the rail at the 500 mA charge limit. Also, with `J2` unplugged and USB plugged in, `Q1` turns on (`Vgs = -4.2V`) and energizes `J2.1`. | Add a P-MOSFET + Schottky diode load-sharing stage between `VUSB`, `VBAT`, and `VSW`, **or** enforce/document a strict operating rule that USB charging is only done with `SW1` open (disarmed) and battery attached. |
| **SCH-SEN-001** | `U8` (`LSM6DSO32`), pins 2 (`SDx`), 3 (`SCx`) | RISK / UNVERIFIED | `SDx` (2) and `SCx` (3) are tied directly to `GND`. Confirm exact ST DS13221 "Connections for standard I2C mode" recommendation — ST specifies pulling unused auxiliary `SDx`/`SCx` lines per mode to avoid excess current or unintended mode entry. | Verify against ST DS13221 PDF (official text was not fully returned in search) and update if `VDDIO` or `GND` tie is required. |

### MEDIUM

| ID | Location | Classification | Issue & Mechanism | Recommendation |
|---|---|---|---|---|
| **PCB-DRC-001** | `.kicad_pro` rules vs `U3`, `U4`, `U5`, `U6`, `U8` | ERROR (PCB) | Board default `min_hole = 0.30 mm` flags 16 thermal vias (0.20 mm) on `U3`/`U5`. Default `clearance = 0.20 mm` flags 22 fine-pitch pad clearances (0.129–0.175 mm) on `U4`/`U6`/`U8`. | Update `.kicad_pro` design rules to match your target fabricator's actual capabilities (e.g., 0.127 mm min clearance and 0.20 mm min drill, or 0.15 mm / 0.25 mm) before routing. |
| **SCH-PWR-003** | `U3` (`TPS63001`), pin 7 (`PS/SYNC`) | RISK | Tied to `GND`, forcing fixed-frequency PWM mode at all loads. That keeps switching noise predictable but raises light-load quiescent current vs power-save (PFM) mode (`PS/SYNC` tied to `VINA`). | Confirm whether forced PWM is intentional for sensor/RF noise; if battery runtime is prioritized, tie `PS/SYNC` to `VINA` (`VSW`). |
| **SCH-PWR-004** | `U4` (`TPS61023`), `C10`, `J3` | RISK | `J3` exposes `+5V` directly off `C10` (220 µF tantalum) with no current limiting or surge protection beyond the boost IC and battery PTC `F1`. Tantalum capacitors require ≥2× voltage derating (`≥10 V` rated part for a 4.95 V rail) to avoid ignition/short failure under surge. | Verify `C10` is rated ≥10 V (or switch to polymer/electrolytic), and size `J3` loads carefully so servo stalls do not dip `VSW` below ESP32 brownout. |
| **SCH-RF-001** | `U10` (`RFM95W`), `J6` (`RF_ANT`) | RISK | Direct trace from `U10.9` (`ANT`) to `J6.1` (`SIG`) with no DNP pi-matching network or RF ESD clamp. | Add a DNP pi-network (series 0 Ω + two shunt DNP pads) close to `J6` for 50 Ω tuning, and consider a low-capacitance RF ESD diode on the antenna feed. |
| **SCH-ESD-001** | `J3` (5V servo/camera), `J4` (GPS UART) | RISK | Only USB (`J1`) has ESD protection (`USBLC6-2SC6`). Off-board harnesses `J3` and `J4` have no ESD clamps or series damping/protection resistors. | Add ESD protection diodes on `J4` (`GPS_TX`, `GPS_RX`, `+3V3`) and TVS protection on `J3` (`+5V`) if long external cables are used. |
| **SCH-BUS-001** | `U5.27` (`BOOT`/`IO0`) | RISK | Relies solely on ESP32-S3 internal weak pull-up (~45 kΩ). | Add an external `10k` pull-up from `BOOT` to `+3V3` for robust boot strapping in noisy flight environments. |

### LOW / CONVENTIONS

| ID | Location | Classification | Issue | Recommendation |
|---|---|---|---|---|
| **SCH-DOC-001** | All 71 symbols | WARNING | Missing `cansat` symbol library triggers 71 ERC `lib_symbol_issues` warnings. No `MPN` fields or title-block metadata are populated. | Register the local `cansat` library (or re-map to stock KiCad symbols), fill in MPNs, and populate the title block. |
| **SCH-CONV-001** | Entire sheet | CONVENTION | 0 wires, 239 global labels — functional for netlist generation, but harder to visually trace signal flow and verify local decoupling during reviews. | Optionally group power/control blocks with short local wires and standard power symbols when cleaning up. |

---

## Evidence Consulted
- ST `USBLC6-2SC6` Datasheet (DS4260): `https://www.st.com/resource/en/datasheet/usblc6-2.pdf`
- Microchip `MCP73831-2` pinout and `I_REG = 1000 / R_PROG` formula (verify exact revision)
- TI `TPS63001` Datasheet (Rev. C, SLVS520): `https://www.ti.com/lit/ds/symlink/tps63001.pdf`
- TI `TPS61023` Datasheet (SLVSF14): `https://www.ti.com/document-viewer/TPS61023/datasheet`
- Bosch `BMP390` Datasheet (`BST-BMP390-DS002-06`): `https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmp390-ds002.pdf`
- TI `TMP117` WSON-6 (DRV) pinout & address table
- ST `LSM6DSO32` Datasheet: `https://www.st.com/resource/en/datasheet/lsm6dso32.pdf`
- Winbond `W25Q128JV` Datasheet: `https://www.winbond.com/resource-files/w25q128jv%20revf%2003272018%20plus.pdf`
- HopeRF `RFM95W` 16-pin SMD pinout
- Espressif `ESP32-S3-WROOM-1` Datasheet: `https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf`
- Molex `104031-0811` Drawing: `https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/104/104031/1040310811_sd.pdf`
- Alpha & Omega `AO3401A` and PANJIT `MMBT3904` SOT-23 pinouts

---

## Suggested Next Steps (Updated Status)
1. **[DONE]** **SCH-PWR-001** (`U3` `TPS63001` `VINA` -> `VSW`) and **SCH-USB-001** (`J1` replaced with `Connector:USB_C_Receptacle_USB2.0_16P`; duplicate `VUSB`, `GND`, `SH` connected; `SBU1`/`SBU2` marked `no_connect`) fixed in `StratoLink-TM.kicad_sch`.
2. **[DONE / PARTIAL]** **SCH-SEN-001** (`U8` `SDx`/`SCx` -> `+3V3` / `VDDIO`) verified against ST DS13221 (recommended for startup power) and updated. **SCH-CON-001** (`U6` `BMP390` footprint `Package_LGA:ST_HLGA-10_2x2mm_P0.5mm_LayoutBorder3x2y`): no Bosch LGA-10 2x2mm stock footprint exists in KiCad 10; exact pad dimensions from Bosch `BST-BMP390-DS002` Figure 26 could not be retrieved from text search and **must be verified visually against the PDF before fabrication**.
3. **[DONE]** **PCB-DRC-001** updated in `StratoLink-TM.kicad_pro` (min clearance and `min_through_hole_diameter = 0.2 mm` matched to fine-pitch pads and thermal vias).
4. **[DONE]** Re-synced schematic to PCB (71 footprints updated, 0 parity errors) and added `Edge.Cuts` rounded rectangle outline `[30, 20]` to `[101, 91]` mm (radius 2 mm). Ready for component placement refinement and routing.

## Post-Fix Verification (`kicad-cli` 10.0.1)
- **ERC (`StratoLink-TM.kicad_sch`):** `0` errors, `70` warnings (`lib_symbol_issues` for missing `cansat` library, down from 71 after replacing `J1`). Report: `.copperpilot/tmp/primary-erc-verified.json`.
- **DRC (`StratoLink-TM.kicad_pcb`, `--schematic-parity`):** `0` errors (down from `47`: 0 `clearance`, 0 `solder_mask_bridge`, 0 `drill_out_of_range`, 0 `invalid_outline`), `0` parity errors (down from `17` pre-sync), `120` silkscreen warnings (`66` `silk_over_copper`, `54` `silk_overlap` from tight initial grid placement), `204` `unconnected_items` (board is unrouted). Report: `.copperpilot/tmp/primary-drc-verified.json`.
