import DefaultTheme from 'vitepress/theme'
import { onMounted, onBeforeUnmount, nextTick, watch, defineAsyncComponent } from 'vue'
import { useRoute } from 'vitepress'
import 'katex/dist/katex.min.css'
import 'viewerjs/dist/viewer.css'
import './upstream.css'
import './style.css'
import './branch-labs.css'
import Layout from './Layout.vue'

export default {
  extends: DefaultTheme,
  Layout,
  enhanceApp({ app }) {
    app.component('GraphLayersLab', defineAsyncComponent(() => import('./components/GraphLayersLab.vue')))
    app.component('CardProjectionLab', defineAsyncComponent(() => import('./components/CardProjectionLab.vue')))
    app.component('TopicCheckpointLab', defineAsyncComponent(() => import('./components/TopicCheckpointLab.vue')))
    app.component('IndexPoolLab', defineAsyncComponent(() => import('./components/IndexPoolLab.vue')))
    app.component('ActionCreditLab', defineAsyncComponent(() => import('./components/ActionCreditLab.vue')))
    app.component('MhcMixingLab', defineAsyncComponent(() => import('./components/MhcMixingLab.vue')))
    app.component('LightningStateLab', defineAsyncComponent(() => import('./components/LightningStateLab.vue')))
    app.component('MiniMaxImageBudget', defineAsyncComponent(() => import('./components/MiniMaxImageBudget.vue')))
    app.component('CispoWeightLab', defineAsyncComponent(() => import('./components/CispoWeightLab.vue')))
    app.component('ResponseLengthLab', defineAsyncComponent(() => import('./components/ResponseLengthLab.vue')))
    app.component('WindowFifoLab', defineAsyncComponent(() => import('./components/WindowFifoLab.vue')))
    app.component('SharedPrefixLab', defineAsyncComponent(() => import('./components/SharedPrefixLab.vue')))
    app.component('DenominatorLab', defineAsyncComponent(() => import('./components/DenominatorLab.vue')))
    app.component('SelectionBiasLab', defineAsyncComponent(() => import('./components/SelectionBiasLab.vue')))
    app.component('SparseBlocksLab', defineAsyncComponent(() => import('./components/SparseBlocksLab.vue')))
    app.component('ProbabilityMergeLab', defineAsyncComponent(() => import('./components/ProbabilityMergeLab.vue')))
    app.component('AvReferenceLab', defineAsyncComponent(() => import('./components/AvReferenceLab.vue')))
    app.component('AvClockLab', defineAsyncComponent(() => import('./components/AvClockLab.vue')))
    app.component('MusicHierarchyLab', defineAsyncComponent(() => import('./components/MusicHierarchyLab.vue')))
    app.component('MusicWindowLab', defineAsyncComponent(() => import('./components/MusicWindowLab.vue')))
    app.component('ReferencePrefixLab', defineAsyncComponent(() => import('./components/ReferencePrefixLab.vue')))
    app.component('AffineDensityLab', defineAsyncComponent(() => import('./components/AffineDensityLab.vue')))
    app.component('JudgeAgreementLab', defineAsyncComponent(() => import('./components/JudgeAgreementLab.vue')))
    app.component('ProofSelectionLab', defineAsyncComponent(() => import('./components/ProofSelectionLab.vue')))
    app.component('ExpertCapacityLab', defineAsyncComponent(() => import('./components/ExpertCapacityLab.vue')))
    app.component('KVStorageLab', defineAsyncComponent(() => import('./components/KVStorageLab.vue')))
    app.component('HeadGeometryLab', defineAsyncComponent(() => import('./components/HeadGeometryLab.vue')))
    app.component('ModeBoundaryLab', defineAsyncComponent(() => import('./components/ModeBoundaryLab.vue')))
    app.component('StateCarryLab', defineAsyncComponent(() => import('./components/StateCarryLab.vue')))
    app.component('AdaptiveBudgetLab', defineAsyncComponent(() => import('./components/AdaptiveBudgetLab.vue')))
    app.component('RuleRevisionLab', defineAsyncComponent(() => import('./components/RuleRevisionLab.vue')))
    app.component('DraftVerificationLab', defineAsyncComponent(() => import('./components/DraftVerificationLab.vue')))
    app.component('Hy4IndexPathLab', defineAsyncComponent(() => import('./components/Hy4IndexPathLab.vue')))
    app.component('Hy4FourStreamsLab', defineAsyncComponent(() => import('./components/Hy4FourStreamsLab.vue')))
    app.component('OcrFaithfulCellsLab', defineAsyncComponent(() => import('./components/OcrFaithfulCellsLab.vue')))
    app.component('OcrDraftRoundLab', defineAsyncComponent(() => import('./components/OcrDraftRoundLab.vue')))
    app.component('ChapterIntroduction', defineAsyncComponent(() => import('./components/ChapterIntroduction.vue')))
    app.component('MemoryEstimator', defineAsyncComponent(() => import('./components/MemoryEstimator.vue')))
    app.component('ImageLatentPathLab', defineAsyncComponent(() => import('./components/ImageLatentPathLab.vue')))
    app.component('ImageConditionMaskLab', defineAsyncComponent(() => import('./components/ImageConditionMaskLab.vue')))
    app.component('VideoConditionLab', defineAsyncComponent(() => import('./components/VideoConditionLab.vue')))
    app.component('VideoSparseBlocksLab', defineAsyncComponent(() => import('./components/VideoSparseBlocksLab.vue')))
    app.component('AudioClockLab', defineAsyncComponent(() => import('./components/AudioClockLab.vue')))
    app.component('AudioEditEvidenceLab', defineAsyncComponent(() => import('./components/AudioEditEvidenceLab.vue')))
    app.component('SurfaceEvidenceLab', defineAsyncComponent(() => import('./components/SurfaceEvidenceLab.vue')))
    app.component('SharedMaterialLab', defineAsyncComponent(() => import('./components/SharedMaterialLab.vue')))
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
    app.component('OneParameterLab', defineAsyncComponent(() => import('./components/OneParameterLab.vue')))
    app.component('SamplingLab', defineAsyncComponent(() => import('./components/SamplingLab.vue')))
    app.component('AttentionLab', defineAsyncComponent(() => import('./components/AttentionLab.vue')))
    app.component('LearningHome', defineAsyncComponent(() => import('./components/LearningHome.vue')))
    app.component('ContentDirectory', defineAsyncComponent(() => import('./components/ContentDirectory.vue')))
    app.component('ReadingLibrary', defineAsyncComponent(() => import('./components/ReadingLibrary.vue')))
    app.component('TokenExplorer', defineAsyncComponent(() => import('./components/TokenExplorer.vue')))
    app.component('AssistantRequestWalkthrough', defineAsyncComponent(() => import('./components/AssistantRequestWalkthrough.vue')))
    app.component('ImageInputWalkthrough', defineAsyncComponent(() => import('./components/ImageInputWalkthrough.vue')))
    app.component('ImageAxisFlip', defineAsyncComponent(() => import('./components/ImageAxisFlip.vue')))
    app.component('VisualSequenceWalkthrough', defineAsyncComponent(() => import('./components/VisualSequenceWalkthrough.vue')))
    app.component('ImageTextAlignment', defineAsyncComponent(() => import('./components/ImageTextAlignment.vue')))
    app.component('VisualLanguageConnectors', defineAsyncComponent(() => import('./components/VisualLanguageConnectors.vue')))
    app.component('ImageResolutionExplorer', defineAsyncComponent(() => import('./components/ImageResolutionExplorer.vue')))
    app.component('MultimodalInstructionLab', defineAsyncComponent(() => import('./components/MultimodalInstructionLab.vue')))
    app.component('VisualEvidenceLab', defineAsyncComponent(() => import('./components/VisualEvidenceLab.vue')))
    app.component('AudioInputLab', defineAsyncComponent(() => import('./components/AudioInputLab.vue')))
    app.component('SpeechRecognitionLab', defineAsyncComponent(() => import('./components/SpeechRecognitionLab.vue')))
    app.component('SpeechGenerationLab', defineAsyncComponent(() => import('./components/SpeechGenerationLab.vue')))
    app.component('VideoTimeLab', defineAsyncComponent(() => import('./components/VideoTimeLab.vue')))
    app.component('ImageDiffusionLab', defineAsyncComponent(() => import('./components/ImageDiffusionLab.vue')))
    app.component('LatentImageLab', defineAsyncComponent(() => import('./components/LatentImageLab.vue')))
    app.component('DiffusionTransformerLab', defineAsyncComponent(() => import('./components/DiffusionTransformerLab.vue')))
    app.component('FlowMatchingLab', defineAsyncComponent(() => import('./components/FlowMatchingLab.vue')))
    app.component('VideoGenerationLab', defineAsyncComponent(() => import('./components/VideoGenerationLab.vue')))
    app.component('UnifiedMultimodalLab', defineAsyncComponent(() => import('./components/UnifiedMultimodalLab.vue')))
    app.component('EvidenceNotebookLab', defineAsyncComponent(() => import('./components/EvidenceNotebookLab.vue')))
    app.component('ResearchQuestionLab', defineAsyncComponent(() => import('./components/ResearchQuestionLab.vue')))
    app.component('ResearchEvidenceLab', defineAsyncComponent(() => import('./components/ResearchEvidenceLab.vue')))
    app.component('ReplicationTargetLab', defineAsyncComponent(() => import('./components/ReplicationTargetLab.vue')))
    app.component('ControlledComparisonLab', defineAsyncComponent(() => import('./components/ControlledComparisonLab.vue')))
    app.component('FailureEvidenceLab', defineAsyncComponent(() => import('./components/FailureEvidenceLab.vue')))
    app.component('ResearchRecordsLab', defineAsyncComponent(() => import('./components/ResearchRecordsLab.vue')))
    app.component('SmallLmProjectLab', defineAsyncComponent(() => import('./components/SmallLmProjectLab.vue')))
    app.component('CapabilityProjectLab', defineAsyncComponent(() => import('./components/CapabilityProjectLab.vue')))
    app.component('AssistantResearchLab', defineAsyncComponent(() => import('./components/AssistantResearchLab.vue')))
    app.component('ResearchReportingLab', defineAsyncComponent(() => import('./components/ResearchReportingLab.vue')))
    app.component('TinyStoriesLab', defineAsyncComponent(() => import('./components/TinyStoriesLab.vue')))
    app.component('GlmInfillingLab', defineAsyncComponent(() => import('./components/GlmInfillingLab.vue')))
    app.component('RejectionSamplingLab', defineAsyncComponent(() => import('./components/RejectionSamplingLab.vue')))
    app.component('IndexReuseLab', defineAsyncComponent(() => import('./components/IndexReuseLab.vue')))
    app.component('Glm5AsyncLab', defineAsyncComponent(() => import('./components/Glm5AsyncLab.vue')))
    app.component('GlmvCurriculumLab', defineAsyncComponent(() => import('./components/GlmvCurriculumLab.vue')))
    app.component('Glm45RewardLab', defineAsyncComponent(() => import('./components/Glm45RewardLab.vue')))
    app.component('ChatGlmContextLab', defineAsyncComponent(() => import('./components/ChatGlmContextLab.vue')))
    app.component('GradientShrinkLab', defineAsyncComponent(() => import('./components/GradientShrinkLab.vue')))
    app.component('MermaidDiagram', defineAsyncComponent(() => import('./components/MermaidDiagram.vue')))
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
