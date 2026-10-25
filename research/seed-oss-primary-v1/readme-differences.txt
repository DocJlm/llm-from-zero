--- GitHub-fixed-README

+++ Seed-OSS-36B-Base/README.md

@@ -1,2 +1,10 @@

+---
+license: apache-2.0
+pipeline_tag: text-generation
+library_name: transformers
+tags:
+- vllm
+---
+
 <div align="center">
  👋 Hi, everyone!
@@ -27,4 +35,7 @@

     <img src="https://img.shields.io/badge/License-Apache2.0-blue"></a>
 </p>
+
+> [!NOTE]
+> This model card is dedicated to the `Seed-OSS-36B-Base` model.
 
 ## News
@@ -487,5 +498,5 @@

 ## Quick Start
 ```shell
-pip install transformers>=4.56.1
+pip install git+https://github.com/huggingface/transformers.git@56d68c6706ee052b445e1e476056ed92ac5eb383
 ```
 
@@ -555,9 +566,9 @@

 
 ### vLLM
-Use vllm >= 0.10.2 or higher for inference.
+Use vllm >= 0.10.0 or higher for inference.
 
 - First install vLLM with Seed-OSS support version:
 ```shell
-pip install vllm>=0.10.2
+VLLM_USE_PRECOMPILED=1 VLLM_TEST_USE_PRECOMPILED_NIGHTLY_WHEEL=1 pip install git+https://github.com/vllm-project/vllm.git
 ```
 
@@ -617,2 +628,3 @@

 
 Founded in 2023, ByteDance Seed Team is dedicated to crafting the industry's most advanced AI foundation models. The team aspires to become a world-class research team and make significant contributions to the advancement of science and society.
+

--- GitHub-fixed-README

+++ Seed-OSS-36B-Base-woSyn/README.md

@@ -1,2 +1,10 @@

+---
+license: apache-2.0
+pipeline_tag: text-generation
+library_name: transformers
+tags:
+- vllm
+---
+
 <div align="center">
  👋 Hi, everyone!
@@ -27,4 +35,7 @@

     <img src="https://img.shields.io/badge/License-Apache2.0-blue"></a>
 </p>
+
+> [!NOTE]
+> This model card is dedicated to the `Seed-OSS-36B-Base-woSyn` model.
 
 ## News
@@ -487,5 +498,5 @@

 ## Quick Start
 ```shell
-pip install transformers>=4.56.1
+pip install git+https://github.com/huggingface/transformers.git@56d68c6706ee052b445e1e476056ed92ac5eb383
 ```
 
@@ -555,9 +566,9 @@

 
 ### vLLM
-Use vllm >= 0.10.2 or higher for inference.
+Use vllm >= 0.10.0 or higher for inference.
 
 - First install vLLM with Seed-OSS support version:
 ```shell
-pip install vllm>=0.10.2
+VLLM_USE_PRECOMPILED=1 VLLM_TEST_USE_PRECOMPILED_NIGHTLY_WHEEL=1 pip install git+https://github.com/vllm-project/vllm.git
 ```
 
@@ -617,2 +628,3 @@

 
 Founded in 2023, ByteDance Seed Team is dedicated to crafting the industry's most advanced AI foundation models. The team aspires to become a world-class research team and make significant contributions to the advancement of science and society.
+

--- GitHub-fixed-README

+++ Seed-OSS-36B-Instruct/README.md

@@ -1,2 +1,10 @@

+---
+license: apache-2.0
+pipeline_tag: text-generation
+library_name: transformers
+tags:
+- vllm
+---
+
 <div align="center">
  👋 Hi, everyone!
@@ -27,4 +35,7 @@

     <img src="https://img.shields.io/badge/License-Apache2.0-blue"></a>
 </p>
+
+> [!NOTE]
+> This model card is dedicated to the `Seed-OSS-36B-Base-Instruct` model.
 
 ## News
@@ -487,5 +498,5 @@

 ## Quick Start
 ```shell
-pip install transformers>=4.56.1
+pip install git+https://github.com/huggingface/transformers.git@56d68c6706ee052b445e1e476056ed92ac5eb383
 ```
 
@@ -555,9 +566,9 @@

 
 ### vLLM
-Use vllm >= 0.10.2 or higher for inference.
+Use vllm >= 0.10.0 or higher for inference.
 
 - First install vLLM with Seed-OSS support version:
 ```shell
-pip install vllm>=0.10.2
+VLLM_USE_PRECOMPILED=1 VLLM_TEST_USE_PRECOMPILED_NIGHTLY_WHEEL=1 pip install git+https://github.com/vllm-project/vllm.git
 ```
 
@@ -617,2 +628,3 @@

 
 Founded in 2023, ByteDance Seed Team is dedicated to crafting the industry's most advanced AI foundation models. The team aspires to become a world-class research team and make significant contributions to the advancement of science and society.
+
