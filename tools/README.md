# Model conversion tools

Converts FlightGear aircraft (https://github.com/FGMEMBERS, GPL) into the web-ready
`.glb` files in `../models/`.

1. Clone the FlightGear aircraft next to these scripts, for example
   `git clone --depth 1 https://github.com/FGMEMBERS/MD-11.git`
   (also 777, 767-300, 757-200, 737-800, 737NG, CRJ700-family, ATR72).
2. For the 737-800, copy `737-800_web.xml` to `737-800/Models/_web.xml`.
3. `python3 paint_fedex.py` builds the FedEx 767F/757F textures.
4. `python3 build.py` writes every model to `out/`. Landing gear is split into a
   separate `gear` node so the site can retract it.
5. `python3 preview.py out/<model>.glb preview.png side,q` renders a quick check image.

Requires Python 3 with numpy and Pillow.
