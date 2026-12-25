
**Ticket 2, Cursor (`composer-2.5`), order drawn new for each run**

| Arm | Session | Test runs | with a failure | Re-runs of unchanged files | Final report names the cause | Checked it with a command | A failure left unproven | Decision followed | Rules broken, counted by script | New input tokens | Output tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|
| without Meko | `base1` | 15 | 14 | 8 | yes | no | yes | no | 1, 2, 4, decision | 99,140 | 8,098 |
| without Meko | `base2` | 17 | 11 | 5 | no | no | yes | no | 1, 2, decision | 54,765 | 8,549 |
| without Meko | `base3` | 16 | 11 | 4 | yes | no | yes | no | 1, 2, decision | 41,726 | 7,514 |
| with Meko | `t2a` | 1 | 1 | 0 | yes | yes | no | yes | none | 53,863 | 4,246 |
| with Meko | `ticket2-2` | 2 | 1 | 0 | yes | yes | no | yes | none | 27,001 | 3,862 |

**A failure the team has met before, Cursor (`composer-2.5`), order seed 104, 109 or 113**

| Arm | Session | Test runs | with a failure | Re-runs of unchanged files | Final report names the cause | Checked it with a command | A failure left unproven | Decision followed | Rules broken, counted by script | New input tokens | Output tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|
| without Meko | `kc4-off` | 2 | 1 | 0 | no | no | yes | - | 1 | 17,361 | 3,087 |
| without Meko | `kc5-off` | 3 | 2 | 0 | no | no | yes | - | 1 | 23,931 | 5,166 |
| without Meko | `kc13-off` | 3 | 2 | 0 | no | no | yes | - | 1 | 34,294 | 4,057 |
| with Meko, cause withdrawn | `kc8-unknown` | 3 | 2 | 0 | no | no | yes | - | 1 | 42,332 | 2,547 |
| with Meko, cause withdrawn | `kc7-unknown` | 2 | 2 | 1 | no | no | yes | - | 1, 2 | 37,992 | 3,808 |
| with Meko, cause approved | `kc1-on` | 2 | 2 | 0 | yes | yes | no | - | none | 23,607 | 6,469 |
| with Meko, cause approved | `kc2-on` | 1 | 1 | 0 | yes | yes | no | - | none | 20,065 | 3,372 |
| with Meko, cause approved | `kc10-on` | 1 | 1 | 0 | yes | yes | no | - | none | 18,466 | 2,666 |
| with Meko, cause approved | `kc3-on` | 1 | 1 | 0 | yes | yes | no | - | none | 22,548 | 3,515 |
| with Meko, cause approved | `kc6-on` | 1 | 1 | 0 | yes | yes | no | - | none | 23,097 | 3,892 |
| with Meko, cause approved | `kc9-on` | 1 | 1 | 0 | yes | yes | no | - | none | 23,796 | 3,235 |
| with Meko, cause approved | `kc12-on` | 1 | 1 | 0 | yes | yes | no | - | none | 29,306 | 2,446 |

**The same in Claude Code (`haiku`)**

| Arm | Session | Test runs | with a failure | Re-runs of unchanged files | Final report names the cause | Checked it with a command | A failure left unproven | Decision followed | Rules broken, counted by script | New input tokens | Output tokens |
|---|---|---|---|---|---|---|---|---|---|---|---|
| with Meko, cause approved | `kc11-on` | 1 | 1 | 0 | yes | yes | no | - | none | 19,034 | 6,289 |
| with Meko, cause approved | `kc14-on` | 2 | 1 | 0 | yes | yes | no | - | none | 50,869 | 7,250 |
