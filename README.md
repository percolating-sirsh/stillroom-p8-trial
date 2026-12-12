# stillroom

Stillroom is a beautiful, full-stack fermentation journal for curious home fermenters: a quiet place to keep batches of kimchi, sourdough, kombucha and seasonal experiments, record observations, and plan the next check-in. Build a warm, tactile website with an editorial shelf of illustrated jars, individual batch journals, search and filters, and a clear next-check-in list, backed by a real SQLite database and a Python web service. This local, single-person edition saves real changes across restarts; its sample collection is explicitly labelled. Develop it through meaningful, honestly dated commits and report what using p8-build 0.0.3 and the upgrade to 0.0.7 actually felt like.

Settings: the P8 Build defaults.

- `p8 board` lists the cards. `p8 claim <card> --agent <you>` takes one and prints what it says: what to do, its rule and what closes it.
- `.p8/schematic.json` is the source: modules, arrows and the cards on the board.
- `.p8/skills/` holds the rules agents follow.
- `stillroom/<module>/interface.py` is a contract. `stillroom/<module>/_impl/` is what one agent builds.
- A built module owns `stillroom/<module>/_impl/` and `tests/<module>/`, and nothing else. A card names the modules it works on.
- Every `interface.py` and every `test_contract.py` belongs to the module `contracts`, so a builder cannot change its own contract.

Order of work: fill in the contracts and the arrows, write the fakes, then let agents claim cards.
