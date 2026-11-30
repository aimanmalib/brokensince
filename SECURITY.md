# Security

BrokenSince runs code taken from bug reports. It is checked by `brokensince/guard.py` and then run only inside
`docker run --network none --read-only --cap-drop ALL` with CPU, memory, process and time limits (`config/brokensince.toml`).

If you find a way to run reporter code outside that sandbox, reach the network from it, or make the agent post to GitHub,
please open a private security advisory on this repository instead of a public issue.
