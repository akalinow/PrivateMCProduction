#!/usr/bin/env python3

import os
import datetime

from python.utilityFunctions import *
#########################################
#########################################
#MinBias sample for the L1 rate estimation: MinBias signal event + PU200 (classic mixing).
#Measured with CMSSW_20_1_0_pre4: peak RSS 3.89 GB (2 events), ~5 min/event with pileup read over xrootd.
generator_fragment = "Configuration/Generator/python/MinBias_14TeV_pythia8_TuneCP5_cfi.py"

era = "Run2029"
workAreaName = "tasks_MinBias"
eventsPerJob = 200
numberOfJobs = 5000
outLFNDirBase = "/store/user/akalinow/Data/MinBias/"
#storage_element="T3_CH_CERNBOX"
storage_element="T1_PL_NCBJ_Disk"
#tag: <release>_<PU>_<date><tagVersion>, e.g. 20_1_0_p4_PU200_13_11_2026_v4
tagVersion = "_v4"
withPileUp = True
withReco = False
runLocal = False
#Output event content. Event size measured on the 20_1_0_p4_PU200_10_11_2026 sample (MinBias + PU200):
#  full      - FEVTSIM content from customize_outputCommands:                23.7 MB/event (1.18 GB per 50 event job)
#  thin_noPX - only what phase2GMT_DataDump.py reads:                         0.42 MB/event (21 MB per 50 event job)
#  thin_wPX  - thin_noPX + Phase-2 tracker digis for the L1TrackTrigger rerun: 1.29 MB/event (65 MB per 50 event job)
eventContent = "thin_wPX"
#########################################
#########################################
releaseTag = os.environ["CMSSW_VERSION"].replace("CMSSW_","").replace("_pre","_p")
puLabel = "PU200" if withPileUp else "PU0"
outputDatasetTag = releaseTag+"_"+puLabel+datetime.date.today().strftime("_%d_%m_%Y")+tagVersion
if eventContent!="full":
    outputDatasetTag += "_"+eventContent
requestName = "MinBias_"+puLabel+"_"+era+"_"+outputDatasetTag

process = runCMSDriver(era, withPileUp, withReco, generator_fragment)
process.FEVTSIMoutput.fileName = 'MinBias_PU200.root'
process = setEventContent(process, eventContent)
dumpProcess(process, "PSet.py")

prepareCrabCfg(workAreaName, eventsPerJob, numberOfJobs,
               outLFNDirBase, storage_element,
               requestName, outputDatasetTag,
               maxMemoryMB = 5000 if withPileUp else 3000,
               siteWhitelist = pileupSites(era) if withPileUp else [])

if not runLocal:
    os.system("crab submit -c crabTmp.py")
    os.system("rm -f PSet.py* crabTmp.py*")
########################################################
