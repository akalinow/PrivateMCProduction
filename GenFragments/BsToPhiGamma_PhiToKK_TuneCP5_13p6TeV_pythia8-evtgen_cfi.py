#Bs -> phi(1020) gamma, phi -> K+ K- at 13.6 TeV (Run3), Pythia8 CP5 + EvtGen.
#Same generator setup as BdToJpsiPi0_JpsiToMuMu_Pi0ToGG_TuneCP5_13p6TeV_pythia8-evtgen_cfi.py
import FWCore.ParameterSet.Config as cms
from Configuration.Generator.Pythia8CommonSettings_cfi import *
from Configuration.Generator.MCTunesRun3ECM13p6TeV.PythiaCP5Settings_cfi import *
from GeneratorInterface.EvtGenInterface.EvtGenSetting_cff import *

_generator = cms.EDFilter("Pythia8GeneratorFilter",
    comEnergy = cms.double(13600.0),
    pythiaHepMCVerbosity = cms.untracked.bool(False),
    maxEventsToPrint = cms.untracked.int32(0),
    pythiaPylistVerbosity = cms.untracked.int32(0),
    ExternalDecays = cms.PSet(
        EvtGen130 = cms.untracked.PSet(
            decay_table = cms.string('GeneratorInterface/EvtGenInterface/data/DECAY_2014_NOLONGLIFE.DEC'),
            particle_property_file = cms.FileInPath('GeneratorInterface/EvtGenInterface/data/evt_2014.pdl'),
            user_decay_embedded = cms.vstring(
                '#',
                'Alias       MyB_s      B_s0',
                'Alias       Myanti-B_s anti-B_s0',
                'ChargeConj  Myanti-B_s MyB_s',
                '#',
                'Alias       MyPhi      phi',
                'ChargeConj  MyPhi      MyPhi',
                '#',
                'Decay MyB_s',
                '1.000       MyPhi   gamma      SVP_HELAMP 1.0 0.0 1.0 0.0;',
                'Enddecay',
                'CDecay Myanti-B_s',
                '#',
                'Decay MyPhi',
                '1.000       K+      K-         VSS;',
                'Enddecay',
                'End'
            ),
            list_forced_decays = cms.vstring('MyB_s', 'Myanti-B_s'),
            operates_on_particles = cms.vint32(),
            convertPythiaCodes = cms.untracked.bool(False)
        ),
        parameterSets = cms.vstring('EvtGen130')
    ),
    PythiaParameters = cms.PSet(
        pythia8CommonSettingsBlock,
        pythia8CP5SettingsBlock,
        processParameters = cms.vstring(
            'SoftQCD:nonDiffractive = on',
            'PTFilter:filter = on',         #keep only events with a b quark
            'PTFilter:quarkToFilter = 5',
            'PTFilter:scaleToFilter = 1.0'
        ),
        parameterSets = cms.vstring('pythia8CommonSettings',
                                    'pythia8CP5Settings',
                                    'processParameters',
        )
    )
)
_generator.PythiaParameters.processParameters.extend(EvtGenExtraParticles)

from GeneratorInterface.Core.ExternalGeneratorFilter import ExternalGeneratorFilter
generator = ExternalGeneratorFilter(_generator)

###########
# Filters #
###########
#B_s0 or anti-B_s0 in the event
bfilter = cms.EDFilter("PythiaFilter", ParticleID = cms.untracked.int32(531))

#B_s0 -> phi gamma (the forced decay; after B_s mixing this is the decaying B_s),
#photon within the ECAL acceptance
decayfilter = cms.EDFilter("PythiaDauVFilter",
    verbose         = cms.untracked.int32(0),
    NumberDaughters = cms.untracked.int32(2),
    MotherID        = cms.untracked.int32(0),
    ParticleID      = cms.untracked.int32(531),
    DaughterIDs     = cms.untracked.vint32(333, 22),
    MinPt           = cms.untracked.vdouble(0.0, 1.0),
    MinEta          = cms.untracked.vdouble(-99999., -2.5),
    MaxEta          = cms.untracked.vdouble( 99999.,  2.5)
)

#phi -> K+ K- with both kaons within the tracker acceptance
phifilter = cms.EDFilter("PythiaDauVFilter",
    verbose         = cms.untracked.int32(0),
    NumberDaughters = cms.untracked.int32(2),
    MotherID        = cms.untracked.int32(531),
    ParticleID      = cms.untracked.int32(333),
    DaughterIDs     = cms.untracked.vint32(321, -321),
    MinPt           = cms.untracked.vdouble(1.0, 1.0),
    MinEta          = cms.untracked.vdouble(-2.5, -2.5),
    MaxEta          = cms.untracked.vdouble( 2.5,  2.5)
)

ProductionFilterSequence = cms.Sequence(generator*bfilter*decayfilter*phifilter)
