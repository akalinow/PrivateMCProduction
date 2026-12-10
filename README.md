# PrivateMCProduction
Python scripts for running private Monte Carlo event production for the CMS experiment as the LHC.

## Installation

Setup of the CMSSW_20_1_0_pre4 area (el9_amd64_gcc14). Only the geometry packages are checked out from CMSSW;
the private customisations (e.g. `customize_L1MuonOnly`, thin event content) are in
`UserCode/OmtfAnalysis/python/privateCustomizations.py`. The private generator fragments are read from
`Configuration/GenProduction/python/GenFragments/`, a link to the [GenFragments](GenFragments) directory of this repository.

```Shell
scram project CMSSW CMSSW_20_1_0_pre4
cd CMSSW_20_1_0_pre4/src/
cmsenv
git cms-init
git cms-addpkg Configuration/Geometry Geometry/CMSCommonData

mkdir -p Configuration/GenProduction/
git clone git@github.com:cms-sw/genproductions.git Configuration/GenProduction
mv  Configuration/GenProduction/genfragments Configuration/GenProduction/python
rm -rf  Configuration/GenProduction/python/ThirteenTeV/DisappTrksAMSB/
rm -rf  Configuration/GenProduction/python/ThirteenTeV/DelayedJets/
rm -rf  Configuration/GenProduction/python/ThirteenTeV/DMSIMP_Extensions
rm -f   Configuration/GenProduction/python/EightTeV/Exotica_HSCP_SIM_cfi.py

git clone git@github.com:akalinow/usercode-OmtfAnalysis UserCode/ -b devel_AK_20_1_0_pre4

cd ../../
git clone git@github.com:akalinow/PrivateMCProduction.git -b devel_20_1_0_p4
cd PrivateMCProduction
ln -s $PWD/GenFragments $CMSSW_BASE/src/Configuration/GenProduction/python/GenFragments
cd $CMSSW_BASE/src && scram b -j 8
```

Production settings: era `Run2029` (`--era Phase2C26I13M9 --conditions auto:phase2_realistic --geometry ExtendedRun4D128`).
The B physics scripts (`submitJobs_BPhys*.py`, era `Run2024`) run in a CMSSW_14_0_21 area that needs only the GenFragments
link and `UserCode/OmtfAnalysis/python/privateCustomizations.py` (the same file as in `devel_AK_20_1_0_pre4`):

```Shell
scram project CMSSW CMSSW_14_0_21
cd CMSSW_14_0_21/src/
cmsenv
mkdir -p Configuration/GenProduction/python UserCode/OmtfAnalysis/python
ln -s <path to>/PrivateMCProduction/GenFragments Configuration/GenProduction/python/GenFragments
cp <path to>/CMSSW_20_1_0_pre4/src/UserCode/OmtfAnalysis/python/privateCustomizations.py UserCode/OmtfAnalysis/python/
scram b -j 8
```

Run the submission scripts after `cmsenv` and `source /cvmfs/cms.cern.ch/common/crab-setup.sh`.
CRAB needs a grid proxy (`voms-proxy-init -voms cms`).

## Run instructions

* the private generator fragment templates are stored in the [GenFragments](GenFragments) directory
* the details of the generator configuration are set in functions located in [python/utilityFunctions.py
](python/utilityFunctions.py) file

The jobs are submitted with command depending on the process to generate:

* single muons with flat pt spectrum in three bins: [1,10], [10,100], [100, 1000].
```Shell
./submitJobs_SingleMuFlatPt.py
```

* single muons with flat spectrum in 1/pt in range [1,100].
```Shell
./submitJobs_SingleMuOneOverPt.py
```

* exotic scansions: HSCP and displaced:

```Shell
submitJobs_SingleStauFlatPt.py
submitJobs_SingleStopFlatPt.py
submitJobs_SingleDisplacedMuFlatPt.py
```

  The displacement range of `submitJobs_SingleDisplacedMuFlatPt.py` is set in mm:
  `dxyRange = (0,3000)`, `LxyMax = 3000`, `LzMax = 1000` (muons up to 3 m from the beam line, tag suffix `_dxy3m`).

* MinBias with PU200 for the rate estimation (classic mixing with the Phase2Fall26 MinBias GEN-SIM,
jobs whitelisted to the sites hosting the pileup):

```Shell
./submitJobs_MinBias.py
```

* B physics samples for Run3 (Pythia8 + EvtGen, 13.6 TeV, `BdToJpsiPi0` and `BsToPhiGamma`) with the Run3 pileup
from the central 2024 PreMix library and full reconstruction (`HLT:2024v14`, `RAW2DIGI`, `L1Reco`, `RECO`, `RECOSIM`)
in one job (CMSSW_14_0_21). Each sample is prepared in a separate python process;
`./submitJobs_BPhys.py <sampleName>` prepares a single sample. The generator filter efficiency and the timing
are documented in the `samples` dictionary of the script.

```Shell
./submitJobs_BPhys.py
```

  MiniAOD (PAT step) from the published FEVTSIM datasets (CRAB publishes only one output dataset per task):

```Shell
./submitJobs_BPhys_MiniAOD.py
```

## Copying output from the Świerk SE (T1_PL_NCBJ_Disk)

Scripts in [python](python), for the CRAB analysis output `/store/user/akalinow/Data/Analysis/<tag>`.
Both copy only files that are missing locally (or have a different size), so they can be rerun after resubmissions.

* [python/copyFromNCBJ.sh](python/copyFromNCBJ.sh): lists the tag with `xrdfs` and copies the files with `xrdcp`.
  Run in the container after `cmsenv` (grid proxy needed), in the directory that will hold `<tag>/`:

```Shell
cd analysis_DataDump_<release>
<path to>/PrivateMCProduction/python/copyFromNCBJ.sh <tag> [nParallel]
```

  It writes `<tag>.list.sizes`, the log `<tag>.copy.log` and the failed files in `<tag>.missing.sizes`.

* [python/copyViaLxplus.sh](python/copyViaLxplus.sh): for files that fail with `Redirect limit has been reached`.
  Some Świerk pool nodes have only IPv6 addresses, so hosts without IPv6 cannot read them; the files are read on lxplus
  and streamed back over ssh. Run outside the container, in an interactive terminal (lxplus password), with a local grid proxy:

```Shell
<path to>/PrivateMCProduction/python/copyViaLxplus.sh <tag>.missing.sizes <tag> [remoteBasePath] [nParallel]
```

## Common settings of the submission scripts

| Variable | Meaning |
|---|---|
| `runLocal` | `True`: only write `PSet.py` and `crabTmp.py` (e.g. for a local `cmsRun PSet.py` test), no `crab submit` |
| `storage_element` | `T3_CH_CERNBOX` (default) or `T1_PL_NCBJ_Disk` (Świerk SE, used for the PU200 samples) |
| `tagVersion` | suffix of the output dataset tag `<release>_<PU>_<date><tagVersion>` |
| `withPileUp`, `withReco` | pileup mixing (classic mixing for `Run2029`, PreMix for `Run2024`) and the RECO steps |
| `eventContent` | `full` (`customize_outputCommands`), `thin_noPX` or `thin_wPX` (Phase-2 thin content for the L1 muon studies, `thin_wPX` keeps the Phase-2 tracker digis for the L1 track trigger rerun) |

The eta range is set in the submission script:
```Python
etaRange = (-2.5,2.5)
```

other kinematic parameters are assumed to be fixed, and are set dedicated functions defined in [python/utilityFunctions.py](python/utilityFunctions.py).