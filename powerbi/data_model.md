# Data model

| Table | Grain | Key relationships |
|---|---|---|
| dim_property | one row per property | property_id |
| dim_element | one row per fabric element | element -> property (single property sample) |
| dim_room | one row per room | room |
| dim_measure | one row per measure (standalone impact) | id |
| fact_scenario | one row per retrofit scenario | scenario |
| fact_monthly | scenario x month | scenario -> fact_scenario[scenario] |
| fact_zone | one row per non-domestic zone | zone |

Relationships: `fact_monthly[scenario]` many-to-one `fact_scenario[scenario]`.
Other tables are small dimensions for slicers/cards in the sample pack; in a
multi-property deployment add property_id keys throughout (the SQLite schema
already carries them).
