# Business model

> Hypotheses for the pitch, not validated numbers. Figures marked *(Skooly deck)* come from Skooly's own
> materials and have not been independently verified. Re-check prices before quoting them.

## The problem in one sentence

Children are still forgotten in vehicles: in the US alone more than 1,000 children have died in hot cars since
1998 ([NHTSA via CDOT, 2025](https://www.codot.gov/safety/shift-into-safe-news/2025/july/more-than-1-000-u-s-children-have-died-in-hot-cars-since-1998-nhtsa-says-midland-reporter-telegram)),
and a school bus in a Gulf summer heats up fast. Today the last check is one tired person walking the aisle.

## Why now

- The car industry already treats this as a safety feature: Euro NCAP scores **child presence detection** in
  its rating protocols ([Euro NCAP CPD protocol](https://cdn.euroncap.com/media/83740/euro-ncap-cpd-test-and-assessment-protocol-v13.pdf)).
  Buses, minibuses and older fleets have nothing comparable.
- Edge AI boards are now cheap enough to put one in every bus: the Arduino UNO Q 4GB launched at **$59**
  ([CNX Software, Jan 2026](https://www.cnx-software.com/2026/01/21/arduino-uno-q-4gb-board-with-4gb-ram-32gb-storage-available-59/)).
- Skooly already sells to schools: CabinGuard is an add-on, not a new company. *(Skooly deck: 7,000+ private and
  international schools and 1M+ students in the target market.)*

## Customer, user, payer

| Role | Who | What they get |
|---|---|---|
| Payer | School or school-transport operator | Fewer incidents, an audit trail, a feature parents ask about |
| User | Driver / bus attendant | A 10-second check and a clear instruction (walk the aisle / seat 3B) |
| Beneficiary | Children and parents | Nobody left behind; parents notified through the existing Skooly app |
| Channel | Skooly's existing school contracts | Upsell to current customers first |

## Revenue model (hypothesis)

**Hardware-as-a-service per bus**, bundled into the Skooly subscription:

| Item | Assumption | Note |
|---|---|---|
| Device bill of materials | ~$110-150 per bus: UNO Q 4GB ($59), USB camera, sensors, enclosure, cabling | Prototype estimate; production would use a custom board and fewer modules |
| Price | SAR 49-79 per bus per month on top of Skooly | Test with 3 pilot schools |
| Payback for the operator | One avoided incident is worth far more than a fleet's yearly cost | Do not put a number on a child's life in the pitch |
| Gross margin target | 60%+ after the first year (hardware paid back in ~4-6 months) | Hypothesis |

Optional tiers: **Basic** (on-board alarm + local log), **Connected** (sync to Skooly, parent and school alerts,
monthly safety report), **Fleet** (dashboard across buses, compliance export).

## Go-to-market

1. **Pilot (3 months):** 3 schools, 10 buses, installed with the existing Skooly RFID readers. Measure false-recheck rate and driver time per check.
2. **Evidence pack:** pilot results + tamper-evident logs as compliance evidence for school boards and regulators.
3. **Scale:** offer to every Skooly school; partner with school-transport operators and bus integrators.

## Moat

- Integration with Skooly's boarding records (we know who got on, so we know who must get off).
- Field data and recorded traces that improve the model and thresholds, kept on-device and de-identified.
- A safety design that refuses to fake a green light: easier to trust, easier to certify later.

## Risks

| Risk | Mitigation |
|---|---|
| Drivers ignore frequent RECHECKs | Tune on pilot data; show the exact seat and reason; escalation only for URGENT |
| Privacy concerns from parents | No faces, no video stored, on-device only; say it plainly in the parent app |
| Liability if a child is missed | Positioned as an aid, never a replacement; human confirmation required; audit log |
| Heat and vibration in real buses | Automotive-grade enclosure and power in the production design |
