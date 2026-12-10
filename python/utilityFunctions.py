import os, math, glob
from termcolor import colored

import FWCore.ParameterSet.Config as cms

from crab3 import *
#########################################
#########################################
#Phase-2 has no PREMIX library, so Run2029 uses classic mixing with MinBias GEN-SIM (as in the central Phase2Fall26 PU200 production)
#Run3 uses the central PreMix library (Run3_2024 conditions, as in RunIII2024Summer24DRPremix)
pileup_datasets = {
    "Run2024":"/Neutrino_E-10_gun/RunIIISummer24PrePremix-Premixlib2024_140X_mcRun3_2024_realistic_v26-v1/PREMIX",
    "Run2029":"/MinBias_TuneCP5_14TeV-pythia8/Phase2Fall26GS-minbias_200X_mcRun4_realistic_v1-v1/GEN-SIM",
    }
pileup_inputs = {
    "Run2023":" ",
    "Run2024":"--pileup_input dbs:"+pileup_datasets["Run2024"],
    "Run2029":"--pileup AVE_200_BX_25ns --pileup_input dbs:"+pileup_datasets["Run2029"],
    }
#########################################
#########################################
def pileupSites(era):
    '''Sites with a disk replica of the pileup dataset. CRAB has no pileup input,
       so jobs are whitelisted to these sites to read the pileup from local storage.'''

    if era not in pileup_datasets:
        return []
    query = "site dataset="+pileup_datasets[era]
    sites = os.popen('dasgoclient -query="'+query+'"').read().split()
    #T1 disk endpoints (e.g. T1_US_FNAL_Disk) run jobs under the T1 site name
    sites = [aSite.replace("_Disk","") for aSite in sites if not aSite.endswith("_Tape")]
    sites = sorted(set(sites))
    print(colored("Pileup sites:","blue"),sites)
    return sites
#########################################
#########################################
eras_conditions = {
    "Run2024":"--era Run3_2024  --conditions auto:phase1_2024_realistic --geometry DB:Extended",
    "Run2029":"--era Phase2C17I13M9  --conditions auto:phase2_realistic_T33 --geometry ExtendedRun4D110",
    }
#auto:phase2_realistic_T33 was removed from autoCond in CMSSW_20_X. Use the default Phase-2 GT there,
#together with the geometry and era it is meant for (Run4D128 in CMSSW_20_1_X).
from Configuration.AlCa.autoCond import autoCond
if "phase2_realistic_T33" not in autoCond:
    eras_conditions["Run2029"] = "--era Phase2C26I13M9  --conditions auto:phase2_realistic --geometry ExtendedRun4D128"
#########################################
#########################################
#HLT menu used in RunIII2024Summer24DRPremix
hltMenu_Run2024 = "2024v14"
#########################################
#########################################
def enableHLTESModules(process, hltMenu):
    '''With HLT and offline RECO in one process, several HLT ES modules (e.g. the HCAL Alpaka
       hcalMahiConditionsESProducer) have the same label as offline ones and end up only in an
       offline Task that is not scheduled. cmsRun disables ES modules that are only in unscheduled
       Tasks (FWCore/ParameterSet/python/Config.py), so the HLT fails with NoRecord
       (HcalMahiConditionsRcd). Take the HLT menu ES modules out of all Tasks, as in an HLT-only job.'''

    import importlib
    hlt = importlib.import_module("HLTrigger.Configuration.HLT_"+hltMenu+"_cff").fragment
    hltES = set(hlt.es_producers_()) | set(hlt.es_sources_())
    nRemoved = 0
    for task in process.tasks.values():
        for label in hltES:
            if hasattr(process, label) and task.contains(getattr(process, label)):
                task.remove(getattr(process, label))
                nRemoved += 1
    print(colored("HLT ES modules taken out of Tasks:","blue"), nRemoved)
    return process
#########################################
#########################################
def runCMSDriver(era, withPileUp, withReco, generator_fragment, withMiniAOD=False):

    # cmsDriver configuration based on following MC request:
    # https://cms-pdmv.cern.ch/mcm/requests?dataset_name=DYToLL_M-10To50_TuneCP5_14TeV-pythia8&page=0&shown=127
    
   
    # cmsDriver configuration based on following MC request:
    #2029 setup:
    #GEN_SIM: 
    #https://cms-pdmv.cern.ch/mcm/requests?prepid=TSG-Phase2Fall22GS-00004
    #
    #DIGI-RECO
    #https://cms-pdmv.cern.ch/mcm/requests?prepid=TSG-Phase2Fall22DRMiniAOD-00060
    
    #2023 setup:
    #GEN-SIM:
    #https://cms-pdmv.cern.ch/mcm/requests?prepid=BTV-Run3Summer23GS-00031
    #DIGI-RECO
    

# cmsDriver command
    CMSSW_BASE = os.environ.get("CMSSW_BASE")
    command = "ln -s ${PWD}/GenFragments "+ CMSSW_BASE+"/src/Configuration/GenProduction/python/"
    os.system(command)
    
    
    premix_switches = "--step GEN,SIM,DIGI,L1"
    if withReco and era=="Run2024":
        #full reconstruction as in RunIII2024Summer24DRPremix (HLT menu 2024v14)
        premix_switches += ",DIGI2RAW,HLT:"+hltMenu_Run2024+",RAW2DIGI,L1Reco,RECO,RECOSIM"
        #MiniAOD (PAT) in the same job, as in RunIII2024Summer24MiniAOD
        if withMiniAOD:
            premix_switches += ",PAT"
        premix_switches += " "
    elif withReco:
        premix_switches += ",DIGI2RAW,HLT:@fake2,RAW2DIGI,RECO,RECOSIM "
    else:
        premix_switches += " "
    if withPileUp:
        premix_switches += pileup_inputs[era]+" "
        #PreMix (DATAMIX step + premix_stage2) only where a premixed library exists, i.e. not for Phase-2
        if era!="Run2029":
            premix_switches = premix_switches.replace("DIGI,","DIGI,DATAMIX,",1)
            premix_switches += "--procModifiers premix_stage2 --datamix PreMix "

    if era=="Run2023":
        premix_switches += "--beamspot  VtxSmearedRealistic "
        premix_switches += "--customise Configuration/DataProcessing/Utils.addMonitoring "
        premix_switches += "--customise UserCode/OmtfAnalysis/privateCustomizations.customize_outputCommands "  

    if era=="Run2024":
        #as in RunIII2024Summer24GS/DRPremix: beam spot from the GT
        premix_switches += "--beamspot DBrealistic "
        premix_switches += "--customise Configuration/DataProcessing/Utils.addMonitoring "
        premix_switches += "--customise UserCode/OmtfAnalysis/privateCustomizations.customize_outputCommands "

    if era=="Run2029":
        premix_switches = premix_switches.replace("DIGI,L1","DIGI,L1TrackTrigger,L1")
        premix_switches += "--beamspot HLLHC14TeV "
        premix_switches += "--customise SLHCUpgradeSimulations/Configuration/aging.customise_aging_1000 "
        premix_switches += "--customise L1Trigger/Configuration/customisePhase2TTOn110.customisePhase2TTOn110 "
        premix_switches += "--customise Configuration/DataProcessing/Utils.addMonitoring "
        premix_switches += "--customise UserCode/OmtfAnalysis/privateCustomizations.customize_L1TkMuonsGmt "
        #Memory reduction, needed to stay below maxMemoryMB=3000 on CRAB (peak RSS 3.13 -> 2.29 GB):
        #run only the muon part of the L1 emulation (incl. Phase-1 uGMT and Phase-2 GMT up to tkMuons)
        premix_switches += "--customise UserCode/OmtfAnalysis/privateCustomizations.customize_L1MuonOnly "
        #and skip ECAL/HCAL/HGCal digitisation (calo SimHits are still produced)
        premix_switches += "--customise UserCode/OmtfAnalysis/privateCustomizations.customize_noCaloDigi "
        premix_switches += "--customise UserCode/OmtfAnalysis/privateCustomizations.customize_outputCommands "
              
    if withReco:
        premix_switches += "--customise UserCode/OmtfAnalysis/privateCustomizations.customize_extra_outputCommands " 

    command = "cmsDriver.py " 
    command += generator_fragment+" "
    command += "--processName fullsim " 
    command += "--fileout file:FEVTSIM.root " 
    if withReco and withMiniAOD:
        #two output modules: FEVTSIMoutput and MINIAODSIMoutput
        command += "--mc --eventcontent FEVTSIM,MINIAODSIM --datatier GEN-SIM-RECO,MINIAODSIM "
    else:
        command += "--mc --eventcontent FEVTSIM "
    command += premix_switches 
    command += eras_conditions[era] +" "
    if withPileUp and withReco and era=="Run2024":
        #Run3 premix + HLT + RECO + PAT: peak RSS 5.08 GB with 2 threads (CMSSW_14_0_21), so request
        #maxMemoryMB=8000 -> numCores=4 in prepareCrabCfg (CRAB allows 1, 2, 4, 8 cores),
        #with the same number of threads here
        command += "--nThreads 4 --nStreams 2 "
    elif withPileUp:
        #PU200 jobs need >3000 MB, so CRAB requires 2 cores and the same number of threads in the PSet.
        #A single stream keeps one event in memory at a time.
        command += "--nThreads 2 --nStreams 1 "
    else:
        command += "--nThreads 1 "
    command += "--python_filename PSet.py -n 2 --no_exec "    

    #custom G4 physics only for the HSCP (stau, stop) fragments
    if generator_fragment.find("Stau")!=-1 or generator_fragment.find("Stop")!=-1:
        command += "--customise SimG4Core/CustomPhysics/Exotica_HSCP_SIM_cfi.customise "

    print(colored("cmsDriver command:\n","blue"),command)
    os.system(command)
    from PSet import process
    if withReco and era=="Run2024":
        #'keep *Track*' from customize_outputCommands also selects the HLT (Alpaka) pixel SoA products,
        #which have no ROOT streamer (FatalRootError for SiPixelHitStatusAndCharge). HLT internal
        #products are not needed; TriggerResults has a different module label and is kept.
        process.FEVTSIMoutput.outputCommands.extend(['drop *_hlt*_*_*',
                                                     'drop *SoA*_*_*_*',
                                                     'drop *Portable*_*_*_*'])
        #With GEN..HLT in one job the generator filter is inserted in all Paths, but not in the HLT
        #EndPath (trigger summary only). It would run SIM on filtered-out events (no HepMCProduct).
        if hasattr(process, "HLTAnalyzerEndpath"):
            process.schedule.remove(process.HLTAnalyzerEndpath)
            del process.HLTAnalyzerEndpath
        process = enableHLTESModules(process, hltMenu_Run2024)
        #PAT reads the trigger from process "HLT". Here the HLT runs in this process, so point the
        #PAT trigger modules to it. (Renaming the process to HLT does not work: offline RECO, e.g.
        #CSCHaloData, would then read TriggerResults of its own process -> unrunnable schedule.)
        process = setPATTriggerProcess(process, process.name_())
    return process
#########################################
#########################################
def setPATTriggerProcess(process, hltProcess):
    '''PAT (MiniAOD) reads the trigger (TriggerResults, hltTriggerSummaryAOD) from process "HLT".
       In the private production HLT runs in the "fullsim" process, together with GEN..RECO.'''

    if hasattr(process, "patTrigger"):
        process.patTrigger.processName = hltProcess
    for label in ["patMuons", "patDisplacedMuons", "slimmedPatTrigger"]:
        if hasattr(process, label) and hasattr(getattr(process, label), "triggerResults"):
            getattr(process, label).triggerResults = cms.InputTag("TriggerResults", "", hltProcess)
    return process
#########################################
#########################################
def addAODContent(process):
    '''Add the standard AODSIM products to FEVTSIM, so MiniAOD can be made from it later
       (PF candidates, vertices, photons, electrons, jets, MET, generator info, L1 and HLT summary).
       Only the AODSIM keep statements are appended, after all other keep/drop statements, so AOD
       products dropped by the custom content (e.g. hltTriggerSummaryAOD by 'drop *_hlt*_*_*')
       are kept again. Call it after setEventContent and dropIntermediateTracks.'''

    from Configuration.EventContent.EventContent_cff import AODSIMEventContent
    keeps = [c for c in AODSIMEventContent.outputCommands if c.strip().startswith("keep")]
    process.FEVTSIMoutput.outputCommands.extend(keeps)
    print(colored("AODSIM keep statements added to FEVTSIM:","blue"), len(keeps))
    return process
#########################################
#########################################
def adaptGunParameters(process, iPt, sign, etaRange, turnOffG4Secondary, 
                       dxyRange=None, LxyMax=None, LzMax=None):

    chargeNames = ["m", "", "p"]
    pdgIdMap = {"mu":13, "stau":1000015, "stop":1000006}

    if iPt>-1:
        ptRanges = [1, 10, 100, 1000]
        process.source.firstRun = cms.untracked.uint32(iPt+1)
        process.generator.PGunParameters.MinPt = ptRanges[iPt]
        process.generator.PGunParameters.MaxPt = ptRanges[iPt+1]
        fileName = "iPt_"+str(iPt)+"_"+chargeNames[sign+1]
        process.FEVTSIMoutput.fileName =  'SingleMu'+"_"+fileName+'.root'
    else:
        process.source.firstRun = cms.untracked.uint32(1)
        process.generator.PGunParameters.MinOneOverPt = 1.0/100.0
        process.generator.PGunParameters.MaxOneOverPt = 1.0/1.5
        fileName = "OneOverPt_1_100_"+chargeNames[sign+1]
        process.FEVTSIMoutput.fileName =  'SingleMu'+"_"+fileName+'.root'
    if hasattr(process.generator.PGunParameters, "PartID"): #HepMC guns
        process.generator.PGunParameters.PartID = [-sign*13] #muon assumed for HepMC gun
    elif hasattr(process.generator.PGunParameters, "ParticleID"): #Py8 guns
        process.generator.PGunParameters.ParticleID = [-sign*13] #muon
        if hasattr(process.generator, "hscpFlavor"):
            process.generator.PGunParameters.ParticleID = [-sign*pdgIdMap[process.generator.hscpFlavor.value()]]
    process.generator.PGunParameters.MinPhi = -math.pi
    process.generator.PGunParameters.MaxPhi = math.pi
    process.generator.PGunParameters.MinEta = etaRange[0]
    process.generator.PGunParameters.MaxEta = etaRange[1]
    if hasattr(process.generator, "AddAntiParticle"): #HepMC guns
        process.generator.AddAntiParticle = False
    elif hasattr(process.generator.PGunParameters, "AddAntiParticle"): #Py8 guns
        process.generator.PGunParameters.AddAntiParticle = False
    if dxyRange != None and LxyMax!=None and LzMax!=None:
        #set displacement
        process.generator.PGunParameters.dxyMin = dxyRange[0]
        process.generator.PGunParameters.dxyMax = dxyRange[1]
        process.generator.PGunParameters.LxyMax = LxyMax
        process.generator.PGunParameters.LzMax = LzMax
        process.FEVTSIMoutput.fileName = 'Displaced'+process.FEVTSIMoutput.fileName.value()

    if turnOffG4Secondary:
        print(colored("Switching off secondaries in G4","red"))
        process.g4SimHits.StackingAction.KillDeltaRay = True
        process.g4SimHits.StackingAction.KillGamma = True
        process.g4SimHits.StackingAction.KillHeavy = True
        process.g4SimHits.StackingAction.GammaThreshold = 1E9
        process.g4SimHits.StackingAction.SaveAllPrimaryDecayProductsAndConversions = False

    return process
#########################################
#########################################
def adaptStauGunParameters(process, mass):
    
    mass = str(mass)
    process.FEVTSIMoutput.fileName = process.FEVTSIMoutput.fileName.value().replace('Mu','Stau'+mass)
    process.customPhysicsSetup.particlesDef = process.customPhysicsSetup.particlesDef.value().replace('432',mass)
    process.generator.SLHAFileForPythia8 = process.generator.SLHAFileForPythia8.value().replace('432',mass)
    process.generator.massPoint = int(mass)
    process.generator.particleFile = process.generator.particleFile.value().replace('432',mass)
    process.generator.pdtFile = process.generator.pdtFile.value().replace('432',mass)
    process.generator.slhaFile = process.generator.slhaFile.value().replace('432',mass)
    process.customPhysicsSetup.particlesDef = process.customPhysicsSetup.particlesDef.value().replace('432',mass)
    process.g4SimHits.Physics.particlesDef = process.g4SimHits.Physics.particlesDef.value().replace('432',mass)
    return process

#########################################
#########################################
def adaptStopGunParameters(process, mass):
    
    mass = str(mass)
    process.FEVTSIMoutput.fileName = process.FEVTSIMoutput.fileName.value().replace('Mu','Stop'+mass)
    process.customPhysicsSetup.particlesDef = process.customPhysicsSetup.particlesDef.value().replace('400',mass)
    process.generator.SLHAFileForPythia8 = process.generator.SLHAFileForPythia8.value().replace('400',mass)
    process.generator.massPoint = int(mass)
    process.generator.particleFile = process.generator.particleFile.value().replace('400',mass)
    process.generator.pdtFile = process.generator.pdtFile.value().replace('400',mass)
    process.generator.slhaFile = process.generator.slhaFile.value().replace('400',mass)
    process.customPhysicsSetup.particlesDef = process.customPhysicsSetup.particlesDef.value().replace('400',mass)
    process.g4SimHits.Physics.particlesDef = process.g4SimHits.Physics.particlesDef.value().replace('400',mass)
    return process 
#########################################
#########################################
#Products read by analysis_DataDump_20_1_0_pre4/phase2GMT_DataDump.py (checked with the
#ReadBranches section of the framework job report, see thinEventContent_cfg.py there).
thinOutputCommands = ['drop *',
                      #gen / sim truth
                      'keep *_genParticles_*_*',
                      'keep *_addPileupInfo_*_*',
                      'keep SimTracks_g4SimHits_*_*',
                      'keep SimVertexs_g4SimHits_*_*',
                      'keep *_mix_MergedTrackTruth_*',
                      #muon system digis and trigger primitives (DT/CSC/RPC/GEM)
                      'keep *_simMuonDTDigis_*_*',
                      'keep *_simMuonCSCDigis_*_*',
                      'keep *_simMuonRPCDigis_*_*',
                      'keep *_simMuonGEMPadDigiClusters_*_*',
                      'keep *_simDtTriggerPrimitiveDigis_*_*',
                      'keep *_simCscTriggerPrimitiveDigis_*_*',
                      'keep *_dtTriggerPhase2PrimitiveDigis_*_*',
                      #Phase-1 track finders and uGMT
                      'keep *_simBmtfDigis_*_*',
                      'keep *_simKBmtfDigis_*_*',
                      'keep *_simOmtfDigis_*_*',
                      'keep *_simEmtfDigis_*_*',
                      'keep *_simEmtfDigisPhase2_*_*',
                      'keep *_simGmtStage2Digis_*_*',
                      #L1 tracks and their truth association (no stubs/clusters)
                      'keep *_l1tTTTracksFromTrackletEmulation_Level1TTTracks_*',
                      'keep *_l1tTTTracksFromExtendedTrackletEmulation_Level1TTTracks_*',
                      'keep *_TTTrackAssociatorFromPixelDigis_Level1TTTracks_*',
                      'keep *_TTTrackAssociatorFromPixelDigisExtended_Level1TTTracks_*',
                      ]
#Phase-2 tracker digis: input to the L1TrackTrigger rerun (TT clusters/stubs/tracks).
#Keep by type: mix:Tracker also holds PixelDigiSimLinks (8.5 MB/event for PU200).
pixelOutputCommands = ['keep Phase2TrackerDigiedmDetSetVector_mix_Tracker_*']

def setEventContent(process, eventContent):
    '''full      - FEVTSIM content as set by customize_outputCommands (~24 MB/event for PU200)
       thin_noPX - only what phase2GMT_DataDump.py reads (~0.4 MB/event for PU200)
       thin_wPX  - thin_noPX + Phase-2 tracker digis, enough to rerun L1TrackTrigger (~1.3 MB/event for PU200)'''

    if eventContent=="full":
        return process
    outputCommands = list(thinOutputCommands)
    if eventContent=="thin_wPX":
        outputCommands += pixelOutputCommands
    elif eventContent!="thin_noPX":
        raise ValueError("Unknown eventContent: "+eventContent+". Use full, thin_noPX or thin_wPX")
    process.FEVTSIMoutput.outputCommands = cms.untracked.vstring(outputCommands)
    return process
#########################################
#########################################
def trimPremixFiles(process, nFiles, seed=12345):
    '''The PreMix library has O(500k) files. cmsDriver puts the full list in the PSet (~90 MB),
       too large for the CRAB sandbox. Keep a reproducible random subset.'''

    if not hasattr(process, "mixData"):
        return process
    import random
    files = list(process.mixData.input.fileNames)
    if len(files)>nFiles:
        files = random.Random(seed).sample(files, nFiles)
    process.mixData.input.fileNames = cms.untracked.vstring(files)
    print(colored("PreMix files kept:","blue"),len(files))
    return process
#########################################
#########################################
def dropIntermediateTracks(process):
    '''Full Run3 RECO: 'keep *Track*' in customize_outputCommands also keeps every intermediate
       tracking collection (iterative step tracks/extras/hits, track candidates, pre-merging
       general tracks, PF tracks): ~90% of FEVTSIM. Drop them, keep generalTracks, muon tracks
       (standAlone/global/tevMuons), TrackingParticles and SimTracks.
       Must be called after setEventContent (drops have to come after the keeps).'''

    process.FEVTSIMoutput.outputCommands.extend([
        'drop *_*StepTracks*_*_*',                 #iterative tracking steps (+PreSplitting)
        'drop *_*StepTrackCandidates*_*_*',
        'drop TrackCandidates_*_*_*',
        'drop *_earlyGeneralTracks_*_*',
        'drop *_preDuplicateMergingGeneralTracks_*_*',
        'drop *_preDuplicateMergingDisplacedTracks_*_*',
        'drop *_mergedDuplicateTracks_*_*',
        'drop *_mergedDuplicateDisplacedTracks_*_*',
        'drop *_displacedRegionalStepInputTracks_*_*',
        'drop *_muonSeededTracks*_*_*',
        'drop *PFRecTrack*_*_*_*',
        'drop *_*FromConversions_*_*',
        'drop *_conversionStepTracks_*_*',
        'drop *_*ghostTracks*_*_*',
        'drop *_*_ghostTracks_*',
    ])
    return process
#########################################
#########################################
def dumpProcess(process, fileName):

    process.MessageLogger.cerr.FwkReport.reportEvery = cms.untracked.int32(1000)

    out = open(fileName,'w')
    out.write(process.dumpPython())
    out.close()
#########################################
#########################################
def prepareCrabCfg(workAreaName,
                   eventsPerJob,
                   numberOfJobs,
                   outLFNDirBase,
                   storage_element,
                   requestName,
                   outputDatasetTag,
                   maxMemoryMB = 3000,
                   siteWhitelist = []):
    
    outputPrimaryDataset = requestName
    print(colored("requestName:","blue"),requestName)          
    print(colored("outputPrimaryDataset:","blue"),outputPrimaryDataset)
    print(colored("outputDatasetTag:","blue"),outputDatasetTag)

    ##Modify CRAB3 configuration
    config.JobType.allowUndistributedCMSSW = True
    config.JobType.pluginName = 'PrivateMC'
    config.JobType.psetName = 'PSet.py'
    #jobs above the limit are killed by CRAB with exit code 50660 (memory is allocated in steps of 250 MB)
    #PU200 (classic mixing) needs more: peak RSS 3.69-3.89 GB measured with CMSSW_20_1_0_pre4
    config.JobType.maxMemoryMB = maxMemoryMB
    #CRAB allows at most 3000 MB for a 1 core job and 2500 MB/core otherwise, so request more cores
    #when more memory is needed. The PSet must use the same number of threads (runCMSDriver sets
    #--nThreads 2 --nStreams 1 for PU jobs, matching numCores=2 for maxMemoryMB=5000)
    #CRAB accepts only numCores in (1, 2, 4, 8): take the smallest allowed value covering the memory
    minCores = 1 if maxMemoryMB<=3000 else math.ceil(maxMemoryMB/2500)
    config.JobType.numCores = min(n for n in (1, 2, 4, 8) if n>=minCores)
    
    config.General.requestName = requestName
    config.General.workArea = workAreaName
    
    config.Data.inputDataset = None
    config.Data.outLFNDirBase = outLFNDirBase+outputDatasetTag
    config.Data.publication = True
    config.Data.outputPrimaryDataset = outputPrimaryDataset
    config.Data.outputDatasetTag = outputDatasetTag

    config.Site.storageSite = storage_element
    #empty list = no restriction; for PU jobs pass pileupSites(era)
    config.Site.whitelist = siteWhitelist

    config.Data.unitsPerJob = eventsPerJob
    config.Data.totalUnits = eventsPerJob*numberOfJobs

    fullWorkDirName = config.General.workArea+"/crab_"+config.General.requestName
    requestExists = len(glob.glob(fullWorkDirName))!=0
    if requestExists:
        print(colored("Request with name: {} exists. Skipping.".format(fullWorkDirName), "red"))
        return

    out = open('crabTmp.py','w')
    out.write(config.pythonise_())
    out.close()    
#########################################
#########################################
