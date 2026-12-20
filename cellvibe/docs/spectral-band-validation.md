# Spectral band integration validation note

**Status:** regression fix and unit-test extension on a review branch. This does not add a biological claim or reproduce the 2026 paper's cohort analysis.

## Boundary convention

The NanoTracker single-recording spectrum uses four descriptive half-open bands:

- 0–100 Hz
- 100–1,000 Hz
- 1,000–15,000 Hz
- 15,000–50,000 Hz

An internal boundary bin belongs to the band that starts at that boundary. When an even-length recording has an exact Nyquist bin, that endpoint is included in the band containing it; for the 100-kHz profile, the 50-kHz Nyquist bin belongs to the final band. This avoids dropping power at the right edge while avoiding double-counting at internal boundaries.

The band integrals are numerical sums of PSD ordinates multiplied by the Fourier-bin spacing. They are descriptive band powers for the selected single trace, not inferred mechanical properties.

## Regression tests added

1. An exact 50-kHz Nyquist-frequency synthetic signal verifies that the sum of the four band integrals equals the integral across the complete one-sided PSD.
2. Multi-dimensional time or force arrays are rejected with a clear validation error rather than being passed into SciPy with ambiguous shape semantics.
3. The previous known-tone, timebase-irregularity, monotonicity and Parseval checks remain in place.

## Evidence boundary

These checks establish software behaviour on synthetic input. They do not validate the distribution of peaks in any U251 cohort, infer a cellular phenotype, calibrate force, or establish a treatment effect. Real-file validation remains limited to the separately documented public NanoTracker file checks.
