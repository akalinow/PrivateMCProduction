#!/usr/bin/env python3

import os
import sys
import glob
import subprocess

from python.utilityFunctions import *
#########################################
#########################################
#MiniAOD (PAT step) from the published FEVTSIM of submitJobs_BPhys.py. The FEVTSIM contains the
#AODSIM products (addAODContent) and the trigger of the "fullsim" process (GEN..HLT..RECO in one job).
#
#Input dataset: /<requestName>/akalinow-<inputTag>-<hash>/USER on phys03, looked up with dasgoclient
#from the sample name and inputTag (the tag of the FEVTSIM production).
samplesToRun = ["BdToJpsiPi0", "BsToPhiGamma"]
inputTag = "14_0_21_PURun3_17_11_2026_v2"
puLabel = "PURun3"
era = "Run2024"
#same conditions as the FEVTSIM production (eras_conditions["Run2024"])
eraConditions = "--era Run3_2024 --conditions auto:phase1_2024_realistic --geometry DB:Extended"
#process name of GEN..HLT..RECO in the FEVTSIM production
hltProcess = "fullsim"

#MiniAOD output is not published: files only, in /store/user/akalinow/Data/<sample>/<input primary dataset>/<tag>_MINIAODSIM/
#FileBased splitting: one FEVTSIM file has ~340 selected events
filesPerJob = 10
storage_element = "T3_CH_CERNBOX"
#The FEVTSIM is at T3_CH_CERNBOX: storage only, no CPU and not in AAA, so CRAB refuses a task with
#inputDataset (SUBMITREFUSED). As in PhaseII/Crab3/submitPrivateDatasetAnalysis.py the jobs read the
#files directly from the EOS xrootd door (userInputFiles + ignoreLocality) at sites close to CERN.
lfnPrefix = "/store/user/akalinow"
pfnPrefix = "root://eosuser.cern.ch//eos/user/a/akalinow"
siteWhitelist = ['T2_CH_CERN', 'T2_CH_CSCS', 'T2_FR_GRIF', 'T2_IT_Pisa', 'T2_DE_DESY']
maxFileNameLength = 255 #CRAB limit for a Data.userInputFiles entry
#output dataset tag: <inputTag>_MINIAODSIM<tagVersion>
tagVersion = ""
runLocal = False
#for runLocal: run cmsRun on this FEVTSIM file (empty: only write PSet_MiniAOD.py and crabTmp.py)
localTestFile = ""
#########################################
#########################################
def findInputDataset(sampleName):
    primary = sampleName+"_"+puLabel+"_"+era+"_"+inputTag
    query = "dataset=/{}/akalinow-{}*/USER instance=prod/phys03".format(primary, inputTag)
    out = subprocess.run(["dasgoclient", "-query", query], capture_output=True, text=True)
    datasets = [d for d in out.stdout.split() if d.startswith("/")]
    if len(datasets)!=1:
        print(colored("Dataset query: "+query, "red"))
        print(colored("Expected one dataset, found: {} {}".format(datasets, out.stderr), "red"))
        return None
    return datasets[0]
#########################################
def inputFilePFNs(dataset):
    query = "file dataset={} instance=prod/phys03".format(dataset)
    out = subprocess.run(["dasgoclient", "-query", query], capture_output=True, text=True)
    lfns = [f for f in out.stdout.split() if f.startswith(lfnPrefix)]
    pfns = [lfn.replace(lfnPrefix, pfnPrefix, 1) for lfn in lfns]
    if len(pfns)==0 or max(len(f) for f in pfns)>maxFileNameLength:
        print(colored("No input files, or PFN longer than {} characters: {}".format(maxFileNameLength, out.stderr), "red"))
        return None
    return pfns
#########################################
def makeMiniAODConfig(fileName):
    command = "cmsDriver.py miniAOD --step PAT --mc "+eraConditions+" "
    command += "--eventcontent MINIAODSIM --datatier MINIAODSIM "
    command += "--filein file:input.root --fileout file:"+fileName+" "
    command += "--python_filename PSet_MiniAOD.py -n -1 --nThreads 1 --no_exec "
    print(colored("cmsDriver command:\n","blue"),command)
    if os.system(command)!=0:
        sys.exit(1)
    sys.path.insert(0, os.getcwd())
    from PSet_MiniAOD import process
    process = setPATTriggerProcess(process, hltProcess)
    process.MessageLogger.cerr.FwkReport.reportEvery = cms.untracked.int32(1000)
    return process
#########################################
def prepareCrabCfgMiniAOD(workAreaName, requestName, inputFiles, outputPrimaryDataset, outputDatasetTag):
    config.General.requestName = requestName
    config.General.workArea = workAreaName
    config.JobType.pluginName = 'Analysis'
    config.JobType.psetName = 'PSet_MiniAOD.py'
    config.JobType.allowUndistributedCMSSW = True
    #measured on the grid with 10 files (~3400 events) per job: up to 3.0 GB (2500 MB -> exit code 50660)
    config.JobType.maxMemoryMB = 4000
    config.JobType.numCores = 1
    config.Data.inputDataset = None
    config.Data.userInputFiles = inputFiles
    config.Data.outputPrimaryDataset = outputPrimaryDataset
    config.Data.ignoreLocality = True
    config.Data.splitting = 'FileBased'
    config.Data.unitsPerJob = filesPerJob
    config.Data.totalUnits = -1
    config.Data.publication = False
    config.Data.outputDatasetTag = outputDatasetTag
    config.Data.outLFNDirBase = "/store/user/akalinow/Data/"+requestName.split("_")[0]+"/"
    config.Site.storageSite = storage_element
    config.Site.whitelist = siteWhitelist
    config.Site.blacklist = []

    if len(glob.glob(workAreaName+"/crab_"+requestName))!=0:
        print(colored("Request {}/crab_{} exists. Skipping.".format(workAreaName, requestName), "red"))
        return False
    out = open('crabTmp_MiniAOD.py','w')
    out.write(config.pythonise_())
    out.close()
    return True
#########################################
#########################################
#each sample in a separate python process: PSet_MiniAOD is cached by python
if len(sys.argv)<2:
    for sampleName in samplesToRun:
        rc = subprocess.call([sys.executable, os.path.abspath(__file__), sampleName])
        if rc!=0:
            print(colored("Sample {} failed with code {}. Stopping.".format(sampleName, rc), "red"))
            sys.exit(rc)
    sys.exit(0)

sampleName = sys.argv[1]
print(colored("Sample:","blue"), sampleName)
outputDatasetTag = inputTag+"_MINIAODSIM"+tagVersion
requestName = sampleName+"_"+puLabel+"_"+era+"_"+outputDatasetTag
fileName = sampleName+"_MINIAODSIM.root"

process = makeMiniAODConfig(fileName)

if runLocal and localTestFile:
    process.source.fileNames = cms.untracked.vstring(localTestFile)
    dumpProcess(process, "PSet_MiniAOD.py")
    sys.exit(os.system("cmsRun PSet_MiniAOD.py")>>8)

dumpProcess(process, "PSet_MiniAOD.py")
inputDataset = findInputDataset(sampleName)
if inputDataset is None:
    sys.exit(1)
print(colored("Input dataset:","blue"), inputDataset)
inputFiles = inputFilePFNs(inputDataset)
if inputFiles is None:
    sys.exit(1)
print(colored("Input files:","blue"), len(inputFiles), "e.g.", inputFiles[0])
if not prepareCrabCfgMiniAOD("tasks_"+sampleName, requestName, inputFiles,
                             inputDataset.split("/")[1], outputDatasetTag):
    sys.exit(0)

if not runLocal:
    os.system("crab submit -c crabTmp_MiniAOD.py")
    os.system("rm -f PSet_MiniAOD.py* crabTmp_MiniAOD.py*")
########################################################
