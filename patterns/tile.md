# M02: attachment traffic and tile locality

Apple's [TBDR explanation](https://developer.apple.com/documentation/metal/tailor-your-apps-for-apple-gpus-and-tile-based-deferred-rendering) and [WWDC20 optimization session](https://developer.apple.com/videos/play/wwdc2020/10632/) distinguish geometry binning from processing fragments in tiles. This does not specify one universal tile size. A render pass may make use of temporary attachment or imageblock data. Cross-pass consumers require preserved content; do not remove a store if another pass needs it. Use independent render/compute capability checks before proposing fusion; ROG and tile shader support are not presumed from GPU names.

## Nominal accounting

At width 1920, height 1080, one single-sample RGBA8 attachment, write and one subsequent logical read imply 16,588,800 bytes/frame before compression, cache reuse, resolves, or discard. At 60 FPS this is 995,328,000 bytes/s. If both operations can be eliminated while preserving the delivered output, the intermediate's logical count becomes zero; the final presentation attachment is unchanged in both versions and not included. This is an accounting comparison, not a claim that those bytes traverse DRAM. `tools/metal.py bandwidth` takes explicit transfer counts, rather than inferring equivalence between passes.

Before adopting a merge, fix image quality, sampling, and render dimensions; compare independent reference, actual output, and GPU counters for baseline and candidate. Account for attachment format, samples and number of logical full-surface transfers. MSAA resolve needs separate source and destination rows; cache/compression/sampling footprint are not captured by this formula. No measured counter: keep performance conclusions UNKNOWN.
