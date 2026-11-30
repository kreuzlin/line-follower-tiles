# Embedded print settings

`x2d_generic_pla.project_settings.json` is embedded as `Metadata/project_settings.config`
in every tile 3MF by `scripts/make_3mf.py` (ADR 0010).

It is generated on macOS with Bambu Studio installed:

```sh
make profile          # = python3 scripts/make_print_profile.py
```

The script flattens the installed system profiles (`Bambu Lab X2D 0.4 nozzle`,
`0.20mm Standard @BBL X2D`, `Generic PLA @BBL X2D 0.4 nozzle`), lets the Bambu Studio CLI
write a project config from them (so every key and format is Bambu's own), and applies
the changes listed in `x2d_generic_pla.source.json` (Bambu Studio version, overrides,
lists padded to two filaments, keys changed against the system process).

Do not edit the JSON by hand; change `make_print_profile.py` and regenerate.
`scripts/check_3mf.py` checks the target values in every 3MF.
