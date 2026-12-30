# Check whether your Pod is ready

[pod.py](pod.py) checks away mode, connectivity, side power and temperature level in that order. It prints the first issue it finds and leaves the settings untouched.

## What you need

Python 3.10+ and a [status snapshot](pod.json). Use JSON booleans for `away`, `online` and `on`. The `level` field is an integer from −10 to +10 on the Pod dial.

## Try it here

```sh
./pod.py < pod.json
```

Expect `Ready at level -2`. Set `online` to `false` in a copy of the sample to test an outage.

## Use it in a shell script

After [connector setup](../connector/), run the following from this folder.

```sh
../connector/eight pod | ./pod.py
```

| Exit code | Meaning |
| --- | --- |
| 0 | The Pod is ready |
| 1 | Away mode is active, the Pod is offline or your side is off |
| 2 | A required reading is missing or invalid |

Check the connector separately if you get a JSON parsing error. A failed upstream call can leave the script with no input.
