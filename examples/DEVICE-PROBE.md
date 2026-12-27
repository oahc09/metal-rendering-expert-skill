# M03 / E01: memoryless depth probe

**Linux:** `python3 tools/metal.py capability examples/device-replay.json` consumes synthetic facts. The only positive assertion is descriptor eligibility in the supplied facts, not hardware support or quality evidence.

**On an approved macOS runner** (not run in this PR):

```sh
xcrun --sdk macosx clang++ -fobjc-arc -mmacosx-version-min=11.0 -framework Foundation -framework Metal tools/probe.mm -o metal-device-probe
./metal-device-probe > device.json
python3 tools/metal.py capability device.json
```

Probes only the default device. Checks the Apple1 family and sample count before attempting a 16×16, single-sample depth32Float memoryless attachment allocation. Does not submit work, read pixels, record hardware serial numbers, or time a frame. A failed allocation rejects this run, not every future allocation on that GPU. Resource reuse across passes remains illegal with memoryless even if allocation succeeds.

Primary sources: [GPU family query](https://developer.apple.com/documentation/metal/mtldevice/supportsfamily(_:)), [sample count query](https://developer.apple.com/documentation/metal/mtldevice/supportstexturesamplecount(_:)), [memoryless restrictions](https://developer.apple.com/documentation/metal/mtlstoragemode/memoryless). Actual SDK build and device performance are outstanding.
