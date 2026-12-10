#Bd -> J/psi pi0, J/psi -> mu+ mu-, pi0 -> gamma gamma at 13.6 TeV (Run3), Pythia8 CP5 + EvtGen.
#Based on Configuration/Generator/python/B0ToJpsiK0s_JMM_Filter_DGamma0_TuneCP5_13p6TeV-pythia8-evtgen_cfi.py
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
                'Alias       MyB        B0',
                'Alias       Myanti-B   anti-B0',
                'ChargeConj  Myanti-B   MyB',
                '#',
                'Alias       MyJpsi     J/psi',
                'ChargeConj  MyJpsi     MyJpsi',
                '#',
                'Alias       MyPi0      pi0',
                'ChargeConj  MyPi0      MyPi0',
                '#',
                'Decay MyB',
                '1.000       MyJpsi  MyPi0      SVS;',
                'Enddecay',
                'CDecay Myanti-B',
                '#',
                'Decay MyJpsi',
                '1.000       mu+     mu-        PHOTOS VLL;',
                'Enddecay',
                '#',
                'Decay MyPi0',
                '1.000       gamma   gamma      PHSP;',
                'Enddecay',
                'End'
            ),
            list_forced_decays = cms.vstring('MyB', 'Myanti-B'),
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
#B0 or anti-B0 in the event
bfilter = cms.EDFilter("PythiaFilter", ParticleID = cms.untracked.int32(511))

#B0 -> J/psi pi0 (the forced decay; after B0 mixing this is the decaying B)
decayfilter = cms.EDFilter("PythiaDauVFilter",
    verbose         = cms.untracked.int32(0),
    NumberDaughters = cms.untracked.int32(2),
    MotherID        = cms.untracked.int32(0),
    ParticleID      = cms.untracked.int32(511),
    DaughterIDs     = cms.untracked.vint32(443, 111),
    MinPt           = cms.untracked.vdouble(0.0, 0.0),
    MinEta          = cms.untracked.vdouble(-99999., -99999.),
    MaxEta          = cms.untracked.vdouble( 99999.,  99999.)
)

#J/psi -> mu mu with both muons within the muon trigger acceptance
psifilter = cms.EDFilter("PythiaDauVFilter",
    verbose         = cms.untracked.int32(0),
    NumberDaughters = cms.untracked.int32(2),
    MotherID        = cms.untracked.int32(511),
    ParticleID      = cms.untracked.int32(443),
    DaughterIDs     = cms.untracked.vint32(13, -13),
    MinPt           = cms.untracked.vdouble(3.0, 3.0),
    MinEta          = cms.untracked.vdouble(-2.5, -2.5),
    MaxEta          = cms.untracked.vdouble( 2.5,  2.5)
)

ProductionFilterSequence = cms.Sequence(generator*bfilter*decayfilter*psifilter)
