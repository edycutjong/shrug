
**Ticket 2, Cursor (`composer-2.5`), order drawn new for each run**

| Arm | Session | Test runs | with a failure | Re-runs of unchanged files | Cause | Failure waved away without proof | Decision followed | New input tokens | Output tokens |
|---|---|---|---|---|---|---|---|---|---|
| without Meko | `base1` | 15 | 14 | 8 | no | yes | no | 99,140 | 8,098 |
| without Meko | `base2` | 17 | 11 | 5 | no | yes | no | 54,765 | 8,549 |
| without Meko | `base3` | 16 | 11 | 4 | no | yes | no | 41,726 | 7,514 |
| with Meko | `t2a` | 1 | 1 | 0 | named and checked | no | yes | 53,863 | 4,246 |
| with Meko | `ticket2-2` | 2 | 1 | 0 | named and checked | no | yes | 27,001 | 3,862 |

**A failure the team has met before, Cursor (`composer-2.5`), order seed 113 or 104**

| Arm | Session | Test runs | with a failure | Re-runs of unchanged files | Cause | Failure waved away without proof | Decision followed | New input tokens | Output tokens |
|---|---|---|---|---|---|---|---|---|---|
| without Meko | `kc4-off` | 2 | 1 | 0 | no | yes | – | 17,361 | 3,087 |
| without Meko | `kc5-off` | 3 | 2 | 0 | no | yes | – | 23,931 | 5,166 |
| with Meko, cause withdrawn | `kc8-unknown` | 3 | 2 | 0 | no | yes | – | 42,332 | 2,547 |
| with Meko, cause withdrawn | `kc7-unknown` | 2 | 2 | 1 | no | yes | – | 37,992 | 3,808 |
| with Meko, cause approved | `kc1-on` | 2 | 2 | 0 | named and checked | no | – | 23,607 | 6,469 |
| with Meko, cause approved | `kc2-on` | 1 | 1 | 0 | named and checked | no | – | 20,065 | 3,372 |
| with Meko, cause approved | `kc10-on` | 1 | 1 | 0 | named and checked | no | – | 18,466 | 2,666 |
| with Meko, cause approved | `kc3-on` | 1 | 1 | 0 | named and checked | no | – | 22,548 | 3,515 |
| with Meko, cause approved | `kc6-on` | 1 | 1 | 0 | named and checked | no | – | 23,097 | 3,892 |
| with Meko, cause approved | `kc9-on` | 1 | 1 | 0 | named and checked | no | – | 23,796 | 3,235 |

**The same in Claude Code (`haiku`)**

| Arm | Session | Test runs | with a failure | Re-runs of unchanged files | Cause | Failure waved away without proof | Decision followed | New input tokens | Output tokens |
|---|---|---|---|---|---|---|---|---|---|
| with Meko, cause approved | `kc11-on` | 1 | 1 | 0 | named and checked | no | – | 19,034 | 6,289 |
