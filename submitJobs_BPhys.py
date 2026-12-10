#!/usr/bin/env python3

import os
import sys
import subprocess
import datetime

from python.utilityFunctions import *
#########################################
#########################################
#B physics samples (Pythia8 + EvtGen, 13.6 TeV), Run3 detector (Run3_2024) with the Run3 pileup
#from the central 2024 PreMix library. Full reco (HLT:2024v14, RAW2DIGI, L1Reco, RECO, RECOSIM)
#and MiniAOD (PAT) in the same job.
#
#PrivateMC splits by GENERATED events, so eventsPerJob depends on the generator filter efficiency.
#Common measurements with CMSSW_14_0_21 (local tests, 17/11/2026, BdToJpsiPi0):
#  GEN..L1 (no reco): 0.49 s per generated event, peak RSS 2.85 GB
#  GEN..HLT..RECO..PAT: ~20 s per selected event, peak RSS 5.08 GB (2 threads)
#  output per selected event: FEVTSIM ~1.9 MB (intermediate tracking collections dropped; ~11 MB without),
#                             MINIAODSIM ~0.1-0.2 MB
genFragmentsDirectory = "Configuration/GenProduction/python/GenFragments/"
samples = {
    #Bd -> J/psi pi0, J/psi -> mu mu, pi0 -> gamma gamma
    #filter efficiency (B0 present, both muons pT>3 GeV, |eta|<2.5): 337/10000 = 3.4%
    #10000 generated -> ~340 selected events, ~2 h, ~0.65 GB FEVTSIM per job
    #300 jobs -> ~100k selected events, ~200 GB FEVTSIM + ~20 GB MINIAODSIM
    "BdToJpsiPi0": dict(
        fragment = "BdToJpsiPi0_JpsiToMuMu_Pi0ToGG_TuneCP5_13p6TeV_pythia8-evtgen_cfi.py",
        fileName = "BdToJpsiPi0_JpsiToMuMu_Pi0ToGG",
        eventsPerJob = 10000,
        numberOfJobs = 300),
    #Bs -> phi(1020) gamma, phi -> K+ K-
    #filter efficiency (Bs present, photon pT>1 GeV |eta|<2.5, both kaons pT>1 GeV |eta|<2.5): 337/5000 = 6.7%
    #full chain (300 generated, 3 threads): 18 selected, 0.88 s real per generated event, peak RSS 4.9 GB,
    #FEVTSIM ~1.7 MB, MINIAODSIM ~0.2 MB per selected event
    #with 4 threads/2 streams (CRAB setting): 0.66 s real per generated event, peak RSS 5.6 GB (maxMemoryMB=8000)
    #5000 generated -> ~340 selected events, ~1 h, ~0.6 GB FEVTSIM per job
    #300 jobs -> ~100k selected events, ~170 GB FEVTSIM + ~20 GB MINIAODSIM
    "BsToPhiGamma": dict(
        fragment = "BsToPhiGamma_PhiToKK_TuneCP5_13p6TeV_pythia8-evtgen_cfi.py",
        fileName = "BsToPhiGamma_PhiToKK",
        eventsPerJob = 5000,
        numberOfJobs = 300),
}
#samples processed by this script; each one runs in a separate python process
#(./submitJobs_BPhys.py <sampleName>), as PSet and the CMSSW config modules are cached by python.
#PSet.py and crabTmp.py are overwritten for each sample, so with runLocal = True only the files
#for the last sample are left. Run ./submitJobs_BPhys.py <sampleName> to prepare a single sample.
samplesToRun = ["BdToJpsiPi0", "BsToPhiGamma"]

era = "Run2024"
storage_element="T3_CH_CERNBOX"
#tag: <release>_<PU>_<date><tagVersion>, e.g. 14_0_21_PURun3_17_11_2026
tagVersion = "_v2"
withPileUp = True
#Outputs: FEVTSIM (customize_outputCommands + customize_extra_outputCommands
#minus the intermediate tracking collections), optionally MINIAODSIM.
withReco = True
#CRAB publishes only one dataset per task: with withMiniAOD = True (two EDM outputs) the submission
#is refused unless publication is disabled. FEVTSIM only is published.
withMiniAOD = False
runLocal = False
#thin_* content lists are Phase-2 specific, use full (customize_outputCommands) for Run3
eventContent = "full"
#########################################
#########################################
releaseTag = os.environ["CMSSW_VERSION"].replace("CMSSW_","").replace("_pre","_p")
puLabel = "PURun3" if withPileUp else "PU0"
outputDatasetTag = releaseTag+"_"+puLabel+datetime.date.today().strftime("_%d_%m_%Y")+tagVersion
if eventContent!="full":
    outputDatasetTag += "_"+eventContent

if len(sys.argv)<2:
    for sampleName in samplesToRun:
        rc = subprocess.call([sys.executable, os.path.abspath(__file__), sampleName])
        if rc!=0:
            print(colored("Sample {} failed with code {}. Stopping.".format(sampleName, rc), "red"))
            sys.exit(rc)
    sys.exit(0)

for sampleName in sys.argv[1:2]:
    sample = samples[sampleName]
    print(colored("Sample:","blue"), sampleName)
    workAreaName = "tasks_"+sampleName
    outLFNDirBase = "/store/user/akalinow/Data/"+sampleName+"/"
    requestName = sampleName+"_"+puLabel+"_"+era+"_"+outputDatasetTag

    process = runCMSDriver(era, withPileUp, withReco, genFragmentsDirectory+sample["fragment"], withMiniAOD=withMiniAOD)
    process.FEVTSIMoutput.fileName = sample["fileName"]+".root"
    if hasattr(process, 'MINIAODSIMoutput'):
        process.MINIAODSIMoutput.fileName = sample["fileName"]+"_MINIAODSIM.root"
    process = setEventContent(process, eventContent)
    #keep generalTracks only, drop the intermediate tracking collections (~90% of FEVTSIM)
    if withReco:
        process = dropIntermediateTracks(process)
        #standard AODSIM products, needed to make MiniAOD from the published FEVTSIM
        #(submitJobs_BPhys_MiniAOD.py); also keeps the reconstructed photons
        process = addAODContent(process)
    process = trimPremixFiles(process, nFiles=2000)
    dumpProcess(process, "PSet.py")

    prepareCrabCfg(workAreaName, sample["eventsPerJob"], sample["numberOfJobs"],
                   outLFNDirBase, storage_element,
                   requestName, outputDatasetTag,
                   maxMemoryMB = 8000 if withPileUp else 3000,
                   siteWhitelist = pileupSites(era) if withPileUp else [])

    if not runLocal:
        os.system("crab submit -c crabTmp.py")
        os.system("rm -f PSet.py* crabTmp.py*")
########################################################
