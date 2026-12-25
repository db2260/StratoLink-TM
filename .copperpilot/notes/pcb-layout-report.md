# StratoLink-TM PCB Layout & Routing Report

## Summary

Completed functional 2-layer PCB placement, design-rule setup, GND copper pour, FreeRouting autorouting, and post-promotion DRC verification for `StratoLink-TM` (`71 × 71 mm` rounded rectangle `Edge.Cuts`, `[30, 20]` to `[101, 91]` mm, radius `2 mm`).

## Design Rules Applied (`StratoLink-TM.kicad_pro`)

- Global minimum clearance: `0.127 mm` (5 mil, standard JLCPCB 2-layer)
- Minimum track width: `0.15 mm`
- Minimum via diameter / drill: `0.45 mm` / `0.25 mm` (`min_through_hole_diameter: 0.20 mm` for `U3` thermal vias)
- Minimum copper-to-edge clearance: `0.40 mm`
- Net classes:
  - `Default`: clearance `0.127 mm`, track `0.20 mm`, via `0.50 / 0.25 mm`
  - `Power` (`+3V3`, `+5V`, `VSW`, `VBAT`, `BAT_*`, `VUSB`, `LX*`, `SW5`): clearance `0.127 mm`, track `0.30 mm`, via `0.55 / 0.25 mm`
  - `USB` (`USB_DP`, `USB_DM`): clearance `0.127 mm`, track `0.22 mm`, via `0.50 / 0.25 mm`
  - `RF` (`RF_ANT`): clearance `0.15 mm`, track `0.30 mm`, via `0.50 / 0.25 mm`

## Functional Floorplan (71/71 Top-Side `F.Cu`, 0 Overlaps, 0 Out of Bounds)

- **MCU (`U5`, ESP32-S3-WROOM-1)**: Top-left `(55.0, 48.75)` with PCB antenna keepout facing top edge (`y = 20 mm`).
- **LoRa RF (`U10`, `J6`, `C23`, `C24`, `R18`)**: Bottom-left `(40.5, 72.0)` with U.FL antenna connector `J6` adjacent.
- **SPI Flash (`U9`, `C22`, `R17`)**: Between `U5` and `U10` along the shared SPI bus.
- **microSD (`J5`, `C15`, `C16`, `R13`, `R14`)**: Bottom-center edge `(68.5, 82.0)`.
- **3.3V Buck-Boost (`U3`, `L1`, `C3`–`C6`)**: Below `U5` / left of `J5`.
- **5V Boost & Buzzer (`U4`, `L2`, `C7`–`C10`, `R6`, `R7`, `J3`, `BZ1`, `D2`, `Q3`, `R10`)**: Bottom-right quadrant.
- **USB-C, Charger, Power Switch, Battery (`J1`, `U1`, `U2`, `Q1`, `Q2`, `F1`, `J2`, `SW1`, `SW2`, `SW3`)**: Right edge.
- **I2C Sensors & GPS (`U6`, `U7`, `U8`, `R15`, `R16`, `C17`–`C21`, `J4`)**: Mid-right strip.
- **Copper Pour**: Solid `GND` plane on `B.Cu` (respecting `U5` antenna keepout).

## Routing & Key Net Metrics

- **Autorouter**: FreeRouting 2.2.4 headless (9 passes, 60 s, final score `995.56`, `0` unrouted signals/power).
- **Copper geometry**: `750` track segments + `113` vias (`863` total items).
- **USB Full-Speed pair**: `USB_DP = 74.43 mm` (2 vias), `USB_DM = 79.32 mm` (3 vias), skew `4.89 mm` (acceptable for USB 2.0 FS 12 Mbps; not tuned for HS 480 Mbps).
- **RF feed**: `RF_ANT = 18.73 mm` (0 vias).
- **Power rails**: `+3V3 = 198.33 mm`, `+5V = 46.50 mm`, `VSW = 106.98 mm`.

## Verification Results (`kicad-cli` 10.0.1, primary `StratoLink-TM.kicad_pcb`)

- **DRC errors**: `0`
- **Schematic parity errors**: `0`
- **Unconnected items**: `2` (both are isolated `B.Cu` `GND` pour pockets inside `Zone [GND] on B.Cu`; all 45 signal and power nets are 100% routed)
- **Warnings**: `71` silkscreen warnings (`36` `silk_over_copper`, `35` `silk_overlap` on tightly packed passive reference designators)

## Open Follow-Up Items Before Fabrication

1. Stitch or remove the 2 remaining isolated `B.Cu` `GND` pour pockets in KiCad before generating Gerbers.
2. Clean up/reposition the overlapping `F.SilkS` reference designators (`71` warnings).
3. Verify `U6` (`BMP390`) footprint against Figure 26 of Bosch `BST-BMP390-DS002` (carried over from schematic review).
4. Optional: tune `RF_ANT` (`18.73 mm`) as a 50-ohm coplanar waveguide and add a ground-via fence around the RF region.
