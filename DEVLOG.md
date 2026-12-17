# India road area

## 17 December 2026

The original state comparison raised two questions. Could we get down to taluks and tehsils? Could we account for the width of each road?

Only 42,594 of 13,991,835 NIC road features had a non-null width, including zeros. The older India-only Microsoft extract omitted widths. The April 2025 Southern Asia archive retained them.

The estimator reads the archive in batches. It clips roads to LGD polygons because the country tag is approximate. Sharing a prepared geometry index across threads caused a crash. Each worker process now builds its own index.

The first static map used quintiles. The final PNG uses continuous colour centred on the median. The browser version retains fixed bands for lookup.

The main unresolved question is how Microsoft handles narrow streets. The minimum width among the 14,889,142 India-tagged features was 6.99 metres.
