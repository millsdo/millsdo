# Airplane model pipeline

Scripts used to turn FlightGear aircraft (GPL, cloned from github.com/FGMEMBERS) into the .glb files in /models.

- compose.py: builds one .glb from a FlightGear aircraft folder and its model .xml (`--tex old.png=new.png` swaps a livery, `--skip` drops parts, `--nogear` leaves the gear out, `--list` shows the parts). The gear goes into its own node so the site can fold it up after takeoff.
- build.py: the recipes for most of the fleet.
- paint_*.py: repaints (UPS 767, American and United CRJs, Allegiant A320, white versions).
- swap_tex.py: replaces a texture inside an existing .glb.
- preview.py: renders a side-view PNG of a .glb for checking.
- anch.py: measures wingtips, tail, nose and fuselage top on every model (the ANCH table in index.html, used to pin the lights).
- fixgear748.py: moves misfiled gear parts between the body and gear nodes (747-8F).
- glbpeek.py: prints a .glb's meshes and extents.
- rwyh.py: builds heights-rwy.json from runway heights measured in the 3D scenery.

The FlightGear source folders themselves are not kept here; clone them again from FGMEMBERS when needed.
- split_rotor.py: splits the EC130's main rotor and tail fan into spinning nodes.
- split_props.py: cuts propellers out of a model into spinning nodes (`--png` draws the cut in red to check it). Hub positions are in SPIN in index.html.
- stretch_aa5.py: stretches the AA-1 model to AA-5 (Traveler, Cheetah, Tiger) length and wingspan.
- tint_glass.py: darkens the windows of a model that has no cabin inside (AA-1, AA-5).
- straight_tail.py: turns the V-tail Bonanza into a straight-tail BE33/BE36 (longer cabin, third window, new fin and tailplane).
- saab2000.py: turns the Saab 340 into a Saab 2000 (fuselage plugs, bigger wing, six-blade propellers, cabin windows).
