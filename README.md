# shelly-blu-clock

Set the clock on a [Shelly BLU H&T Display ZB](https://shelly-api-docs.shelly.cloud/docs-ble/Devices/BLU_ZB/ht_display)
over Bluetooth from a computer, without the Shelly app or a Shelly account.

If you read these sensors through Home Assistant's BTHome integration, you'll find it can't set the clock: BTHome
only receives. This tool writes the sensor's documented GATT characteristics directly with
[bleak](https://github.com/hbldh/bleak).

Not affiliated with or endorsed by Shelly Group.

## Use

Requires [uv](https://docs.astral.sh/uv/). Tested on macOS only; bleak also supports Linux and Windows, but bonding
there is untested.

```bash
uvx --from git+https://github.com/evanrrees/shelly-blu-clock shelly-blu-clock scan
```

| Command | What it does |
| --- | --- |
| `scan` | List H&Ts in range with their signal strength. |
| `set` | Write the local time to the strongest H&T in range whose clock is unset. |
| `resync` | Like `set`, but also overwrite a clock that is already set. Use it after a DST change or for drift. |
| `mode 0` / `mode 1` | Write the clock mode (docs: 0 = 24 h, 1 = 12 h; unverified). |

1. Put the sensor next to the computer, not on it: a warm laptop skews its readings for a while.
2. Press the button once (`SEt`), then 4 times quickly (`BLe`). It stays connectable for about a minute.
3. Run `set`. It retries for 3 minutes and connects to the strongest H&T it sees.
4. The time write needs a bond. On first contact your OS shows a pairing prompt: accept it.

`set` skips any sensor whose clock already reads a real date, so a configured sensor nearby can't take a write meant
for a new one. Keep other unset sensors away while you set each one.

Other settings: 3 quick presses toggle °C/°F. A new unit ships in Zigbee mode; 4 quick presses switch it to Bluetooth.

## Firmware quirks

- The UTC offset characteristic is read as unsigned: -300 min displays as +7:16. So this tool writes local time as
  if it were UTC, with an offset of 0. Run `resync` at each DST change, and `set` after a battery swap (the clock
  resets).
- All units advertise as `SBHT-103C`. After bonding, macOS may rename one to "BLU H&T Display ZB" and give it a new
  identifier.

## Development

```bash
uv sync                          # create .venv and install deps (incl. the dev group)
uvx pre-commit install           # pre-commit + pre-push hooks
uvx pre-commit run --all-files   # everything
uv run pytest --cov              # tests with coverage
```

## License

[MIT](LICENSE)
