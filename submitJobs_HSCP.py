#!/usr/bin/env python3

import os

from python.utilityFunctions import *
#########################################
#########################################
CMSSW_BASE = os.environ.get("CMSSW_BASE")
genFragmentsDirectory = "Configuration/GenProduction/python/ThirteenTeV/HSCP/"

generator_fragments = [
                       #"HSCPstop_M_800_TuneCP5_13TeV_pythia8_cff.py",
                       #"HSCPstop_M_1000_TuneCP5_13TeV_pythia8_cff.py",
                       #"HSCPstop_M_2000_TuneCP5_13TeV_pythia8_cff.py"
                       #"HSCPppstau_M_200_TuneZ2star_13TeV_pythia6_cff.py",
                       "HSCPppstau_M_432_TuneZ2star_13TeV_pythia6_cff.py"                       
                       ]

##Job steering parameters
era = "Run2029"
workAreaName = "tasks_HSCP"
eventsPerJob = 100
numberOfJobs = 10
outLFNDirBase = "/store/user/akalinow/HSCP/"
storage_element="T2_PL_Swierk"
outputDatasetTag = "test_19_12_2022"
withPileUp = False
withReco = False
runLocal = True
#########################################
#########################################
for aGenFragment in generator_fragments:

    requestName = aGenFragment.split("cff")[0].rstrip("_")
    requestName+="_"+era+"_"+outputDatasetTag
    process = runCMSDriver(era, withPileUp, withReco, genFragmentsDirectory+aGenFragment)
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

