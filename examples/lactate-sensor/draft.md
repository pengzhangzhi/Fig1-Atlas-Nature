# A genetically encoded near-infrared sensor for extracellular lactate in live brain tissue

> **This draft is fictional.** It was written to illustrate the Fig1 Atlas workflow. The sensor, the numbers
> and the results below are invented and are not anyone's data. The five published Figure 1s the agent
> recommends in [`answer-1.md`](answer-1.md) are real records from this atlas.

## Abstract

Lactate shuttles between astrocytes and neurons on a second timescale, but the tools to watch it do not.
Enzymatic microelectrodes average over tens of seconds and over hundreds of micrometres, and existing
fluorescent lactate sensors sit in the visible range, where brain tissue scatters. We fused the
lactate-binding domain of a bacterial two-component system to a near-infrared fluorescent protein to make
iLacSnFR, a ratiometric sensor excited at 690 nm. Purified iLacSnFR responds over 0.1-10 mM lactate with a
3.4-fold ratio change, a Kd of 1.2 mM, and no detectable response to pyruvate, glucose, or pH changes within
the physiological range. Expressed under an astrocyte promoter in acute hippocampal slices, it resolves
stimulation-evoked lactate transients with a rise time of 1.8 s, which a co-placed enzymatic electrode cannot
separate from baseline drift. iLacSnFR therefore turns extracellular lactate into an imaging readout at the
spatial and temporal scale on which the shuttle is thought to operate.

## Method notes

- Construct: binding domain inserted into a cpNIR scaffold; three linker libraries screened, 48 variants.
- In vitro: titration curves, selectivity panel against pyruvate / glucose / acetate, pH series 6.8-7.6.
- Slices: AAV, astrocyte promoter, two-photon imaging, Schaffer-collateral stimulation, electrode side by side.
- Not in this paper: in vivo recording, any claim about which cells consume the lactate.

## Where I am stuck

Figure 1 has to make the reader believe the sensor before any biology. I do not know whether to lead with the
design cartoon, the titration data, or the comparison against the electrode — and I have all three.
