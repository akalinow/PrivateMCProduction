#!/usr/bin/env python3

import os
import datetime

from python.utilityFunctions import *
#########################################
#########################################
genFragmentsDirectory = "Configuration/GenProduction/python/GenFragments/"
generator_fragment=genFragmentsDirectory+"DoubleMuPt1to100Eta24_cfi.py"

era = "Run2029"
workAreaName = "tasks_SingleMuFlatPt"
eventsPerJob = 4000
numberOfJobs = 500
outLFNDirBase = "/store/user/akalinow/Data/SingleMu/"
storage_element="T3_CH_CERNBOX"
#tag: <release>_<PU>_<date><tagVersion>, e.g. 20_1_0_p4_PU200_13_11_2026_v4
tagVersion = ""
withPileUp = False
withReco = False
runLocal = False
turnOffG4Secondary = False
#Output event content. Event size measured on the 20_1_0_p4_PU200_10_11_2026 sample (MinBias + PU200):
#  full      - FEVTSIM content from customize_outputCommands:                23.7 MB/event (1.18 GB per 50 event job)
#  thin_noPX - only what phase2GMT_DataDump.py reads:                         0.42 MB/event (21 MB per 50 event job)
#  thin_wPX  - thin_noPX + Phase-2 tracker digis for the L1TrackTrigger rerun: 1.29 MB/event (65 MB per 50 event job)
eventContent = "thin_wPX"

iPtTest = None
signTest = None
etaRange = (-2.5,2.5)# GMT  #(0.8, 1.3) #OMTF
#########################################
#########################################
releaseTag = os.environ["CMSSW_VERSION"].replace("CMSSW_","").replace("_pre","_p")
puLabel = "PU200" if withPileUp else "PU0"
outputDatasetTag = releaseTag+"_"+puLabel+datetime.date.today().strftime("_%d_%m_%Y")+tagVersion
if eventContent!="full":
    outputDatasetTag += "_"+eventContent
for iPt in range(0,3):
    for sign in range(-1,2,2):

        if iPtTest!=None and signTest!=None and (iPt!=iPtTest or sign!=signTest):
            continue  

        requestName = "SingleMu_"+puLabel+"_ch"+str(sign+1)+"_iPt"+str(iPt)+"_"+era+"_"+outputDatasetTag

        process = runCMSDriver(era, withPileUp, withReco, generator_fragment)
        process = adaptGunParameters(process, iPt, sign, etaRange, turnOffG4Secondary)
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
