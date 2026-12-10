# PrivateMCProduction
Python scripts for running private Monte Carlo event production for the CMS experiment as the LHC.

## Installation instructions:

Branches: `devel_20_1_0_p4` (current: CMSSW_20_1_0_pre4, Run2029 Phase-2 and Run3 B physics),
`devel_14_2_1`, `devel_13_1_0`, `devel_12_5_2_p1` (older releases).

* setup of the CMSSW_20_1_0_pre4 area (el9_amd64_gcc14) used for the current production. Only the geometry packages
  are checked out from CMSSW, the private customisations (e.g. `customize_L1MuonOnly`, thin event content) are in
  `UserCode/OmtfAnalysis/python/privateCustomizations.py`:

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
scram b -j 8

cd ../../
git clone git@github.com:akalinow/PrivateMCProduction.git -b devel_20_1_0_p4
cd PrivateMCProduction
ln -s $PWD/GenFragments $CMSSW_BASE/src/Configuration/GenProduction/python/GenFragments
cd $CMSSW_BASE/src && scram b -j 8
```

### Older releases

```Shell
cd CMSSW_14_2_1_pre2/src/
cmsenv
git cms-init 
mkdir -p Configuration/GenProduction/
git clone git@github.com:cms-sw/genproductions.git Configuration/GenProduction
mv  Configuration/GenProduction/genfragments Configuration/GenProduction/python
rm -rf  Configuration/GenProduction/python/ThirteenTeV/DisappTrksAMSB/
rm -rf  Configuration/GenProduction/python/ThirteenTeV/DelayedJets/
rm -rf  Configuration/GenProduction/python/ThirteenTeV/DMSIMP_Extensions
rm -f   Configuration/GenProduction/python/EightTeV/Exotica_HSCP_SIM_cfi.py
scram b -j 4
```

* setup the CMSSW_14_2_1 work area according to the L1PhaseII
  with GeneratorFragments add-ons:

```Shell
 
#Phase-2, NN OMTF, NN for uGMT for displaced, delayed muons
scram project CMSSW CMSSW_14_2_1 -n CMSSW_14_2_1_PhaseII
cd CMSSW_14_2_1_PhaseII/src/
cmsenv
git cms-init
git fetch my-cmssw
git cms-merge-topic -u akalinow/from-CMSSW_14_2_0_pre2_AK_v1

mkdir -p Configuration/GenProduction/
git clone git@github.com:cms-sw/genproductions.git Configuration/GenProduction
mv  Configuration/GenProduction/genfragments Configuration/GenProduction/python
rm -rf  Configuration/GenProduction/python/ThirteenTeV/DisappTrksAMSB/
rm -rf  Configuration/GenProduction/python/ThirteenTeV/DelayedJets/
rm -rf  Configuration/GenProduction/python/ThirteenTeV/DMSIMP_Extensions
rm -f   Configuration/GenProduction/python/EightTeV/Exotica_HSCP_SIM_cfi.py

git cms-addpkg L1Trigger/Phase2L1GMT
git cms-addpkg DataFormats/L1TMuonPhase2
git cms-addpkg L1Trigger/L1TMuon

git clone git@github.com:cms-data/L1Trigger-L1TMuon L1Trigger/L1TMuon/data1
mv L1Trigger/L1TMuon/data1/* L1Trigger/L1TMuon/data 
cd L1Trigger/L1TMuon/data/omtf_config 
scp lxplus.cern.ch:/afs/cern.ch/work/k/kbunkow/public/CMSSW/cmssw_14_x_x/CMSSW_14_2_0_pre2/src/L1Trigger/L1TMuon/data/omtf_config/ExtrapolationFactors_ExtraplMB1nadMB2_R_EtaValueP1Scale_t35.xml ./
scp lxplus.cern.ch:/afs/cern.ch/work/k/kbunkow/public/CMSSW/cmssw_14_x_x/CMSSW_14_2_0_pre2/src/L1Trigger/L1TMuon/data/omtf_config/lutNN_omtfRegression_v430_FP.xml ./
scp lxplus.cern.ch:/afs/cern.ch/work/k/kbunkow/public/CMSSW/cmssw_14_x_x/CMSSW_14_2_0_pre2/src/L1Trigger/L1TMuon/data/omtf_config/Patterns_ExtraplMB1andMB2RFixedP_ValueP1Scale_DT_2_2_2_t35__classProb17_recalib2.xml ./
scp lxplus.cern.ch:/afs/cern.ch/work/k/kbunkow/public/CMSSW/cmssw_14_x_x/CMSSW_14_2_0_pre2/src/L1Trigger/L1TMuon/data/omtf_config/muonMatcherHists_100files_smoothStdDev_withOvf.root ./
scp lxplus.cern.ch:/afs/cern.ch/work/k/kbunkow/public/CMSSW/cmssw_14_x_x/CMSSW_14_2_0_pre2/src/L1Trigger/L1TMuon/data/omtf_config/Patterns_ExtraplMB1nadMB2DTQualAndRFixedP_DT_2_2_t30__classProb17_recalib2.xml
git clone git@github.com:akalinow/usercode-OmtfAnalysis UserCode/ -b devel_AK
```

* fetch this repository:

```Shell
cd ../../../../
git clone git@github.com:akalinow/PrivateMCProduction.git -b devel_14_2_1 #devel_20_1_0_p4 for CMSSW_20_1_0_pre4
cd PrivateMCProduction
```

* the private generator fragments are read from `Configuration/GenProduction/python/GenFragments/`.
  Link the [GenFragments](GenFragments) directory there in every CMSSW area used for production and rebuild:

```Shell
ln -s $PWD/GenFragments $CMSSW_BASE/src/Configuration/GenProduction/python/GenFragments
cd $CMSSW_BASE/src && scram b -j 4
```

### CMSSW areas in use

| Area | Era | Samples |
|---|---|---|
| `CMSSW_20_1_0_pre4` (el9_amd64_gcc14) | `Run2029` (Phase-2, `--era Phase2C26I13M9 --conditions auto:phase2_realistic --geometry ExtendedRun4D128`) | single muons, displaced muons, HSCP, MinBias PU200 |
| `CMSSW_14_0_21` | `Run2024` (Run3, `--era Run3_2024 --conditions auto:phase1_2024_realistic`) | B physics (`submitJobs_BPhys*.py`) |

Run the submission scripts after `cmsenv` in the matching area and `source /cvmfs/cms.cern.ch/common/crab-setup.sh`.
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
in one job. Run in `CMSSW_14_0_21`. Each sample is prepared in a separate python process;
`./submitJobs_BPhys.py <sampleName>` prepares a single sample. The generator filter efficiency and the timing
are documented in the `samples` dictionary of the script.

```Shell
./submitJobs_BPhys.py
```

  MiniAOD (PAT step) from the published FEVTSIM datasets (CRAB publishes only one output dataset per task):

```Shell
./submitJobs_BPhys_MiniAOD.py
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