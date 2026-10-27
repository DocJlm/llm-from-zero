import SharedMaterialLab from './components/SharedMaterialLab.vue'
import SurfaceEvidenceLab from './components/SurfaceEvidenceLab.vue'
import AudioEditEvidenceLab from './components/AudioEditEvidenceLab.vue'
import AudioClockLab from './components/AudioClockLab.vue'
import VideoSparseBlocksLab from './components/VideoSparseBlocksLab.vue'
import VideoConditionLab from './components/VideoConditionLab.vue'
import ImageConditionMaskLab from './components/ImageConditionMaskLab.vue'
import ImageLatentPathLab from './components/ImageLatentPathLab.vue'
import DefaultTheme from 'vitepress/theme'
import { onMounted, onBeforeUnmount, nextTick, watch, defineAsyncComponent } from 'vue'
import { useRoute } from 'vitepress'
import 'katex/dist/katex.min.css'
import 'viewerjs/dist/viewer.css'
import './upstream.css'
import './style.css'
import './branch-labs.css'
import IndexPoolLab from './components/IndexPoolLab.vue'
import ActionCreditLab from './components/ActionCreditLab.vue'
import MhcMixingLab from './components/MhcMixingLab.vue'
import LightningStateLab from './components/LightningStateLab.vue'
import MiniMaxImageBudget from './components/MiniMaxImageBudget.vue'
import CispoWeightLab from './components/CispoWeightLab.vue'
import ResponseLengthLab from './components/ResponseLengthLab.vue'
import WindowFifoLab from './components/WindowFifoLab.vue'
import SharedPrefixLab from './components/SharedPrefixLab.vue'
import DenominatorLab from './components/DenominatorLab.vue'
import SelectionBiasLab from './components/SelectionBiasLab.vue'
import SparseBlocksLab from './components/SparseBlocksLab.vue'
import ProbabilityMergeLab from './components/ProbabilityMergeLab.vue'
import AvReferenceLab from './components/AvReferenceLab.vue'
import AvClockLab from './components/AvClockLab.vue'
import MusicHierarchyLab from './components/MusicHierarchyLab.vue'
import MusicWindowLab from './components/MusicWindowLab.vue'
import ReferencePrefixLab from './components/ReferencePrefixLab.vue'
import AffineDensityLab from './components/AffineDensityLab.vue'
import JudgeAgreementLab from './components/JudgeAgreementLab.vue'
import ProofSelectionLab from './components/ProofSelectionLab.vue'
import ExpertCapacityLab from './components/ExpertCapacityLab.vue'
import KVStorageLab from './components/KVStorageLab.vue'
import HeadGeometryLab from './components/HeadGeometryLab.vue'
import ModeBoundaryLab from './components/ModeBoundaryLab.vue'
import StateCarryLab from './components/StateCarryLab.vue'
import AdaptiveBudgetLab from './components/AdaptiveBudgetLab.vue'
import RuleRevisionLab from './components/RuleRevisionLab.vue'
import DraftVerificationLab from './components/DraftVerificationLab.vue'
import Hy4IndexPathLab from './components/Hy4IndexPathLab.vue'
import Hy4FourStreamsLab from './components/Hy4FourStreamsLab.vue'
import OcrFaithfulCellsLab from './components/OcrFaithfulCellsLab.vue'
import OcrDraftRoundLab from './components/OcrDraftRoundLab.vue'
import Layout from './Layout.vue'
import RejectionSamplingLab from './components/RejectionSamplingLab.vue'
import IndexReuseLab from './components/IndexReuseLab.vue'
import Glm5AsyncLab from './components/Glm5AsyncLab.vue'
import GlmvCurriculumLab from './components/GlmvCurriculumLab.vue'
import Glm45RewardLab from './components/Glm45RewardLab.vue'
import ChatGlmContextLab from './components/ChatGlmContextLab.vue'
import ChapterIntroduction from './components/ChapterIntroduction.vue'
import MemoryEstimator from './components/MemoryEstimator.vue'
import OneParameterLab from './components/OneParameterLab.vue'
import SamplingLab from './components/SamplingLab.vue'
import AttentionLab from './components/AttentionLab.vue'
import LearningHome from './components/LearningHome.vue'
import ContentDirectory from './components/ContentDirectory.vue'
import ReadingLibrary from './components/ReadingLibrary.vue'
import TokenExplorer from './components/TokenExplorer.vue'
import AssistantRequestWalkthrough from './components/AssistantRequestWalkthrough.vue'
import ImageInputWalkthrough from './components/ImageInputWalkthrough.vue'
import VisualSequenceWalkthrough from './components/VisualSequenceWalkthrough.vue'
import ImageTextAlignment from './components/ImageTextAlignment.vue'
import VisualLanguageConnectors from './components/VisualLanguageConnectors.vue'
import ImageResolutionExplorer from './components/ImageResolutionExplorer.vue'
import MultimodalInstructionLab from './components/MultimodalInstructionLab.vue'
import VisualEvidenceLab from './components/VisualEvidenceLab.vue'
import AudioInputLab from './components/AudioInputLab.vue'
import SpeechRecognitionLab from './components/SpeechRecognitionLab.vue'
import SpeechGenerationLab from './components/SpeechGenerationLab.vue'
import VideoTimeLab from './components/VideoTimeLab.vue'
import ImageDiffusionLab from './components/ImageDiffusionLab.vue'
import LatentImageLab from './components/LatentImageLab.vue'
import DiffusionTransformerLab from './components/DiffusionTransformerLab.vue'
import FlowMatchingLab from './components/FlowMatchingLab.vue'
import VideoGenerationLab from './components/VideoGenerationLab.vue'
import UnifiedMultimodalLab from './components/UnifiedMultimodalLab.vue'
import EvidenceNotebookLab from './components/EvidenceNotebookLab.vue'
import ResearchQuestionLab from './components/ResearchQuestionLab.vue'
import ResearchEvidenceLab from './components/ResearchEvidenceLab.vue'
import ReplicationTargetLab from './components/ReplicationTargetLab.vue'
import ControlledComparisonLab from './components/ControlledComparisonLab.vue'
import FailureEvidenceLab from './components/FailureEvidenceLab.vue'
import ResearchRecordsLab from './components/ResearchRecordsLab.vue'
import SmallLmProjectLab from './components/SmallLmProjectLab.vue'
import MermaidDiagram from './components/MermaidDiagram.vue'

export default {
  extends: DefaultTheme,
  Layout,
  enhanceApp({ app }) {
    app.component('IndexPoolLab', IndexPoolLab)
    app.component('ActionCreditLab', ActionCreditLab)
    app.component('MhcMixingLab', MhcMixingLab)
    app.component('LightningStateLab', LightningStateLab)
    app.component('MiniMaxImageBudget', MiniMaxImageBudget)
    app.component('CispoWeightLab', CispoWeightLab)
    app.component('ResponseLengthLab', ResponseLengthLab)
    app.component('WindowFifoLab', WindowFifoLab)
    app.component('SharedPrefixLab', SharedPrefixLab)
    app.component('DenominatorLab', DenominatorLab)
    app.component('SelectionBiasLab', SelectionBiasLab)
    app.component('SparseBlocksLab', SparseBlocksLab)
    app.component('ProbabilityMergeLab', ProbabilityMergeLab)
    app.component('AvReferenceLab', AvReferenceLab)
    app.component('AvClockLab', AvClockLab)
    app.component('MusicHierarchyLab', MusicHierarchyLab)
    app.component('MusicWindowLab', MusicWindowLab)
    app.component('ReferencePrefixLab', ReferencePrefixLab)
    app.component('AffineDensityLab', AffineDensityLab)
    app.component('JudgeAgreementLab', JudgeAgreementLab)
    app.component('ProofSelectionLab', ProofSelectionLab)
    app.component('ExpertCapacityLab', ExpertCapacityLab)
    app.component('KVStorageLab', KVStorageLab)
    app.component('HeadGeometryLab', HeadGeometryLab)
    app.component('ModeBoundaryLab', ModeBoundaryLab)
    app.component('StateCarryLab', StateCarryLab)
    app.component('AdaptiveBudgetLab', AdaptiveBudgetLab)
    app.component('RuleRevisionLab', RuleRevisionLab)
    app.component('DraftVerificationLab', DraftVerificationLab)
    app.component('Hy4IndexPathLab', Hy4IndexPathLab)
    app.component('Hy4FourStreamsLab', Hy4FourStreamsLab)
    app.component('OcrFaithfulCellsLab', OcrFaithfulCellsLab)
    app.component('OcrDraftRoundLab', OcrDraftRoundLab)
    app.component('ChapterIntroduction', ChapterIntroduction)
    app.component('MemoryEstimator', MemoryEstimator)
    app.component('ImageLatentPathLab', ImageLatentPathLab)
    app.component('ImageConditionMaskLab', ImageConditionMaskLab)
    app.component('VideoConditionLab', VideoConditionLab)
    app.component('VideoSparseBlocksLab', VideoSparseBlocksLab)
    app.component('AudioClockLab', AudioClockLab)
    app.component('AudioEditEvidenceLab', AudioEditEvidenceLab)
    app.component('SurfaceEvidenceLab', SurfaceEvidenceLab)
    app.component('SharedMaterialLab', SharedMaterialLab)
    app.component('HiddenBranchLab', defineAsyncComponent(() => import('./components/HiddenBranchLab.vue')))
    app.component('PersistentWorldLab', defineAsyncComponent(() => import('./components/PersistentWorldLab.vue')))
    app.component('TranslationContractLab', defineAsyncComponent(() => import('./components/TranslationContractLab.vue')))
    app.component('TranslationKlLab', defineAsyncComponent(() => import('./components/TranslationKlLab.vue')))
    app.component('TranslationPackedLab', defineAsyncComponent(() => import('./components/TranslationPackedLab.vue')))
    app.component('WarehouseRouteLab', defineAsyncComponent(() => import('./components/WarehouseRouteLab.vue')))
    app.component('SeedAdvantageLab', defineAsyncComponent(() => import('./components/SeedAdvantageLab.vue')))
    app.component('SeedQueueLab', defineAsyncComponent(() => import('./components/SeedQueueLab.vue')))
    app.component('SeedOssShapeLab', defineAsyncComponent(() => import('./components/SeedOssShapeLab.vue')))
    app.component('SeedOssBudgetLab', defineAsyncComponent(() => import('./components/SeedOssBudgetLab.vue')))
    app.component('SeedOssRecoveryLab', defineAsyncComponent(() => import('./components/SeedOssRecoveryLab.vue')))
    app.component('SeedAdaptiveChoiceLab', defineAsyncComponent(() => import('./components/SeedAdaptiveChoiceLab.vue')))
    app.component('SeedBeliefEvidenceLab', defineAsyncComponent(() => import('./components/SeedBeliefEvidenceLab.vue')))
    app.component('SeedBeliefBudgetLab', defineAsyncComponent(() => import('./components/SeedBeliefBudgetLab.vue')))
    app.component('SeedDeliveryLab', defineAsyncComponent(() => import('./components/SeedDeliveryLab.vue')))
    app.component('SeedMetricLedgerLab', defineAsyncComponent(() => import('./components/SeedMetricLedgerLab.vue')))
    app.component('SeedCodeFilterLab', defineAsyncComponent(() => import('./components/SeedCodeFilterLab.vue')))
    app.component('SeedCodeFillingLab', defineAsyncComponent(() => import('./components/SeedCodeFillingLab.vue')))
    app.component('SeedCodeDiffusionLab', defineAsyncComponent(() => import('./components/SeedCodeDiffusionLab.vue')))
    app.component('StableMaskLab', defineAsyncComponent(() => import('./components/StableMaskLab.vue')))
    app.component('StableCacheLab', defineAsyncComponent(() => import('./components/StableCacheLab.vue')))
    app.component('ColaProbabilityLab', defineAsyncComponent(() => import('./components/ColaProbabilityLab.vue')))
    app.component('ColaBlockLab', defineAsyncComponent(() => import('./components/ColaBlockLab.vue')))
    app.component('ProofDependencyLab', defineAsyncComponent(() => import('./components/ProofDependencyLab.vue')))
    app.component('ProofBudgetLab', defineAsyncComponent(() => import('./components/ProofBudgetLab.vue')))
    app.component('VisionBudgetLab', defineAsyncComponent(() => import('./components/VisionBudgetLab.vue')))
    app.component('BagelMechanismLab', defineAsyncComponent(() => import('./components/BagelMechanismLab.vue')))
    app.component('RewardContractLab', defineAsyncComponent(() => import('./components/RewardContractLab.vue')))
    app.component('ImageAccelerationLab', defineAsyncComponent(() => import('./components/ImageAccelerationLab.vue')))
    app.component('CausalVideoBudgetLab', defineAsyncComponent(() => import('./components/CausalVideoBudgetLab.vue')))
    app.component('AVTimelineLab', defineAsyncComponent(() => import('./components/AVTimelineLab.vue')))
    app.component('VideoEvidenceLab', defineAsyncComponent(() => import('./components/VideoEvidenceLab.vue')))
    app.component('ContextSpeechLab', defineAsyncComponent(() => import('./components/ContextSpeechLab.vue')))
    app.component('InterpretationCommitLab', defineAsyncComponent(() => import('./components/InterpretationCommitLab.vue')))
    app.component('SpeechRewardLab', defineAsyncComponent(() => import('./components/SpeechRewardLab.vue')))
    app.component('SpatialCameraLab', defineAsyncComponent(() => import('./components/SpatialCameraLab.vue')))
    app.component('SpatialEvaluationLab', defineAsyncComponent(() => import('./components/SpatialEvaluationLab.vue')))
    app.component('OneParameterLab', OneParameterLab)
    app.component('SamplingLab', SamplingLab)
    app.component('AttentionLab', AttentionLab)
    app.component('LearningHome', LearningHome)
    app.component('ContentDirectory', ContentDirectory)
    app.component('ReadingLibrary', ReadingLibrary)
    app.component('TokenExplorer', TokenExplorer)
    app.component('AssistantRequestWalkthrough', AssistantRequestWalkthrough)
    app.component('ImageInputWalkthrough', ImageInputWalkthrough)
    app.component('VisualSequenceWalkthrough', VisualSequenceWalkthrough)
    app.component('ImageTextAlignment', ImageTextAlignment)
    app.component('VisualLanguageConnectors', VisualLanguageConnectors)
    app.component('ImageResolutionExplorer', ImageResolutionExplorer)
    app.component('MultimodalInstructionLab', MultimodalInstructionLab)
    app.component('VisualEvidenceLab', VisualEvidenceLab)
    app.component('AudioInputLab', AudioInputLab)
    app.component('SpeechRecognitionLab', SpeechRecognitionLab)
    app.component('SpeechGenerationLab', SpeechGenerationLab)
    app.component('VideoTimeLab', VideoTimeLab)
    app.component('ImageDiffusionLab', ImageDiffusionLab)
    app.component('LatentImageLab', LatentImageLab)
    app.component('DiffusionTransformerLab', DiffusionTransformerLab)
    app.component('FlowMatchingLab', FlowMatchingLab)
    app.component('VideoGenerationLab', VideoGenerationLab)
    app.component('UnifiedMultimodalLab', UnifiedMultimodalLab)
    app.component('EvidenceNotebookLab', EvidenceNotebookLab)
    app.component('ResearchQuestionLab', ResearchQuestionLab)
    app.component('ResearchEvidenceLab', ResearchEvidenceLab)
    app.component('ReplicationTargetLab', ReplicationTargetLab)
    app.component('ControlledComparisonLab', ControlledComparisonLab)
    app.component('FailureEvidenceLab', FailureEvidenceLab)
    app.component('ResearchRecordsLab', ResearchRecordsLab)
    app.component('SmallLmProjectLab', SmallLmProjectLab)
    app.component('CapabilityProjectLab', defineAsyncComponent(() => import('./components/CapabilityProjectLab.vue')))
    app.component('AssistantResearchLab', defineAsyncComponent(() => import('./components/AssistantResearchLab.vue')))
    app.component('ResearchReportingLab', defineAsyncComponent(() => import('./components/ResearchReportingLab.vue')))
    app.component('TinyStoriesLab', defineAsyncComponent(() => import('./components/TinyStoriesLab.vue')))
    app.component('GlmInfillingLab', defineAsyncComponent(() => import('./components/GlmInfillingLab.vue')))
    app.component('RejectionSamplingLab', RejectionSamplingLab)
    app.component('IndexReuseLab', IndexReuseLab)
    app.component('Glm5AsyncLab', Glm5AsyncLab)
    app.component('GlmvCurriculumLab', GlmvCurriculumLab)
    app.component('Glm45RewardLab', Glm45RewardLab)
    app.component('ChatGlmContextLab', ChatGlmContextLab)
    app.component('GradientShrinkLab', defineAsyncComponent(() => import('./components/GradientShrinkLab.vue')))
    app.component('MermaidDiagram', MermaidDiagram)
  },
  setup() {
    const route = useRoute()
    let viewer, alive = false, generation = 0
    async function refreshImages() {
      const current = ++generation
      await nextTick()
      const { default: Viewer } = await import('viewerjs')
      if (!alive || current !== generation) return
      viewer?.destroy()
      const article = document.querySelector('.vp-doc')
      if (article) viewer = new Viewer(article, {
        title: true, navbar: false, rotatable: false, scalable: false,
        filter: image => !image.classList.contains('no-viewer'),
        ready() {
          // Viewer 1.11 attaches its instance to the source element before `ready`.
          const labels = { 'zoom-in': '放大', 'zoom-out': '缩小', 'one-to-one': '原始大小', reset: '重置', prev: '上一张', play: '播放图片', next: '下一张', mix: '关闭图片' }
          for (const control of article.viewer.viewer.querySelectorAll('[data-viewer-action]')) {
            const label = labels[control.getAttribute('data-viewer-action')]
            if (label) { control.setAttribute('aria-label', label); control.setAttribute('title', label) }
          }
        }
      })
    }
    onMounted(() => { alive = true; refreshImages() })
    watch(() => route.path, () => { if (alive) refreshImages() })
    onBeforeUnmount(() => { alive = false; generation++; viewer?.destroy() })
  }
}
