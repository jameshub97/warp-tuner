# Warp Tuner

A tuning calculator for Forza Horizon. Enter your car's weight, power and weight distribution, say how it handles, and get a full starting tune: springs, anti-roll bars, aero, ride height, damping, differential, alignment and tyre pressures.

You can run it on your own computer or use the hosted version. Neither requires an account. When you run it locally, what you enter stays on your machine.

![Warp Tuner showing a calculated tune](docs/screenshot.png)

> Fan-made tool. Not affiliated with or endorsed by Microsoft, Turn 10 Studios or Playground Games. "Forza" is their trademark.

## What it does

- **Tune calculator:** springs, ARBs, camber, toe, brake bias, aero, ride height, bump and rebound, tyre pressures and final drive, from your car's specs.
- **Car presets:** quick starting points (lightweight RWD, hot hatch, AWD rally, track car, off-road truck and more).
- **Driver feedback:** say whether the car understeers on entry, oversteers on exit, loses grip mid-corner, feels harsh over bumps or unstable at speed, and the tune adjusts.
- **Differential profiles:** formula-based, or pick a profile for your driving style.
- **Handling notes and range checks:** flags settings likely to cause understeer or oversteer, and values outside sensible ranges.
- **Engine builder:** estimate power, torque, power-to-weight and PI class from an engine swap, aspiration and bolt-on upgrades.
- **CSV export:** download your tune to keep or share.

## Run it

### Option 1: the standalone app (no Python needed)

Download the app for your system from the latest build (Actions tab → **build apps** → the most recent run → Artifacts), then run it. It opens in your browser. Close its window to stop it.

Downloaded apps aren't code-signed, so your system may warn you the first time:

- **macOS:** right-click the app, choose **Open**, then **Open** again.
- **Windows:** in the SmartScreen prompt, choose **More info** → **Run anyway**.

### Option 2: from the source (Python 3.10+)

```bash
git clone https://github.com/jameshub97/warp-tuner.git
cd warp-tuner
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

Your browser opens Warp Tuner. Press **Ctrl+C** in the terminal to stop it.

Options: `python run.py --port 5001` to choose the port, `python run.py --no-browser` to not open a browser. There's also a terminal version: `python -m forza_tune`.

It only listens on `127.0.0.1`, so other devices on your network can't reach it, and Flask's debug mode is never switched on.

### Option 3: hosted on Render

Open [Warp Tuner on Render](https://warp-tuner.onrender.com/). The hosted version sends your inputs to the server for calculation.

The [Render configuration](./render.yaml) installs dependencies with `pip install -r requirements.txt` and starts the web app with `gunicorn app:app`. The local launcher is not used on Render.

## How it calculates

Spring rates scale with the weight on each axle and the stiffness you choose:

```
front spring (kgf/mm) = weight (kg) × front weight % × K × 0.394
rear spring  (kgf/mm) = weight (kg) × rear weight %  × K × 0.394
```

`K` comes from the stiffness preset: 0.10 (Very Soft, off-road) up to 0.50 (Very Stiff, race cars). For example, a 1,271 kg car with 55% at the front on Moderate (K = 0.25) gets 68.9 front and 56.3 rear.

Aero is set between your car's minimum and maximum by the percentage you choose. ARBs, ride height, damping, the differential and tyre pressures are derived from weight distribution, vehicle type and track type, then adjusted by your feedback.

**These are starting points, not perfect tunes.** Every car is different: drive it, then use the feedback sliders to adjust.

## Build the standalone app yourself

```bash
pip install -r requirements.txt pyinstaller
pyinstaller warp-tuner.spec
```

The app is created in `dist/`. Build on each system you want to support: PyInstaller can't build a Windows app on a Mac, or the other way round. The **build apps** workflow does this for Windows, macOS and Linux automatically.

## Make it your own

Warp Tuner is open source so you can mess around with it. Think your Rally springs should be softer, or want a drift diff profile? Change it. These are the easiest places to start:

| To change... | Edit | What's there |
|---|---|---|
| How stiff each spring setting is | `forza_tune/constants.py` | `STIFFNESS_PRESETS`: the K value per setting, from Very Soft (0.10) to Very Stiff (0.50) |
| The car presets in the dropdown | `forza_tune/constants.py` | `CAR_PRESETS`: weight, weight distribution, power, stiffness and vehicle type for each |
| What counts as "out of range" | `forza_tune/constants.py` | `VALIDATION_RANGES`: the limits behind the range warnings |
| Differential profiles | `forza_tune/differential/profiles.py` | `DIFF_PROFILES`: add one with a name, base accel/decel values, notes and a surface |
| Engine swaps and upgrades | `engine_builder/constants.py` | `ENGINE_SWAPS`, `BOLT_ON_UPGRADES`, `ASPIRATION_TYPES` and the `PI_CLASSES` bands |
| The formulas themselves | `forza_tune/tuner.py` | Springs, ARBs, aero, ride height, damping and feedback adjustments |

For example, to add a drift profile, copy one of the entries in `DIFF_PROFILES`, give it a new key and name, and set high rear accel. It appears in the profile dropdown automatically.

After any change:

```bash
python -m pytest
python run.py
```

The tests check the maths still behaves sensibly (stiffer settings give stiffer springs, every preset gives a valid tune) and that bad input is still rejected. If you change a formula on purpose, update the test that checks it, and say why in your commit.

Made something good? Pull requests are welcome: keep changes small, include a test, and explain the tuning reasoning so others can learn from it.

## Tests

```bash
pip install -r requirements-dev.txt
python -m playwright install chromium
pytest
```

- **Unit tests** for the tuning maths: the spring formula, presets, ordering of stiffness levels, aero interpolation.
- **API tests** for bad input: text, missing values, NaN and infinity, negative or huge numbers, out-of-range sliders, wrong types, oversized requests. Each must get a clear `400` explaining which field is wrong, never a crash or a nonsense tune.
- **Browser tests** (Playwright): calculating a tune, the message shown for an empty field, CSV download and the engine builder.

The browser tests are skipped if Playwright isn't installed. GitHub Actions runs everything on every push.

## Project layout

```
run.py              start the app locally and open the browser
app.py              Flask routes
validation.py       checks every input before it reaches the maths
forza_tune/         tuning model, differential profiles, terminal version
engine_builder/     engine power and PI estimator
templates/          the two pages
tests/              unit, API and browser tests
warp-tuner.spec     PyInstaller build
```

## Licence

MIT. See [LICENSE](LICENSE).
