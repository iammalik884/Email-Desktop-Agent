"""
Synthetic research paper data for demonstration purposes.
These are original synthetic papers inspired by classic ML/AI research themes.
"""

SAMPLE_PAPERS = [
    {
        "title": "TransForge: Scaled Attention Mechanisms for Universal Sequence Modeling",
        "abstract": (
            "We introduce TransForge, an architecture that relies entirely on attention mechanisms, "
            "dispensing with recurrence and convolutions entirely. TransForge employs multi-head "
            "self-attention with a novel scaled dot-product formulation and positional encoding scheme. "
            "Experiments on machine translation, document summarization, and protein sequence modeling "
            "demonstrate that TransForge achieves state-of-the-art performance while requiring "
            "significantly less training time through parallelization. Our ablation studies reveal "
            "that the number of attention heads, feedforward dimensionality, and depth all contribute "
            "meaningfully to final performance. We further introduce Sparse TransForge, which reduces "
            "quadratic attention complexity to near-linear using learned sparsity masks."
        ),
        "authors": ["Alexandra Chen", "Marcus Hoffman", "Priya Sharma", "Liang Wei"],
        "year": 2023,
        "keywords": [
            "transformer", "attention mechanism", "self-attention", "sequence modeling",
            "multi-head attention", "positional encoding", "parallelization"
        ],
        "sections": [
            {
                "section_name": "Introduction",
                "content": (
                    "Recurrent neural networks, long short-term memory networks (LSTMs), and gated recurrent "
                    "units (GRUs) have long dominated sequence modeling tasks. These architectures process "
                    "sequences step-by-step, maintaining a hidden state that captures past context. However, "
                    "their sequential nature fundamentally limits parallelization during training, since each "
                    "timestep must wait for the previous one to complete. Memory constraints also hinder "
                    "modeling of long-range dependencies when sequence lengths are large.\n\n"
                    "Convolutional approaches partially address parallelization by operating over local "
                    "windows, but require many layers to capture global context. Attention mechanisms were "
                    "introduced to augment RNNs, allowing direct connections between all positions in the "
                    "sequence. Inspired by their success as a supplementary component, we ask: can a model "
                    "built entirely on attention, without any recurrence or convolution, outperform all "
                    "prior architectures?\n\n"
                    "We answer affirmatively with TransForge. Our architecture uses stacked self-attention "
                    "layers and point-wise feed-forward networks. Crucially, multi-head attention allows the "
                    "model to attend to information from different representational subspaces simultaneously, "
                    "capturing both syntactic and semantic relationships. Positional encodings inject "
                    "sequence order information without recurrence.\n\n"
                    "We validate TransForge on three diverse tasks: English-German machine translation "
                    "(WMT 2014), extractive document summarization (CNN/DailyMail), and protein secondary "
                    "structure prediction (ProteinNet benchmark). TransForge achieves BLEU 29.4 on "
                    "EN-DE translation, ROUGE-L 41.2 on summarization, and Q3 accuracy 85.7 on protein "
                    "prediction—exceeding all prior published results on these benchmarks while training "
                    "4x faster than comparable LSTM baselines."
                )
            },
            {
                "section_name": "Model Architecture",
                "content": (
                    "TransForge follows an encoder-decoder structure where both encoder and decoder consist "
                    "of stacks of identical layers. The encoder maps an input sequence of symbol "
                    "representations (x1, ..., xn) to a sequence of continuous representations z = (z1, ..., zn). "
                    "Given z, the decoder generates an output sequence (y1, ..., ym) one element at a time. "
                    "At each step the model is auto-regressive, consuming previously generated symbols.\n\n"
                    "Each encoder layer contains two sub-layers: a multi-head self-attention mechanism and "
                    "a position-wise fully connected feed-forward network. Residual connections are employed "
                    "around each sub-layer followed by layer normalization. Decoder layers additionally "
                    "include a third sub-layer performing multi-head cross-attention over encoder output. "
                    "Masking in the decoder self-attention prevents positions from attending to subsequent "
                    "positions, preserving the auto-regressive property.\n\n"
                    "The scaled dot-product attention computes compatibility scores between queries Q and "
                    "keys K as QK^T / sqrt(d_k), then applies softmax to obtain attention weights over "
                    "values V. The sqrt(d_k) scaling prevents extremely small gradients in the softmax "
                    "for large dimensionalities. Multi-head attention projects Q, K, V h times with "
                    "different learned projections of dimensions d_k = d_v = d_model / h, runs attention "
                    "in parallel, then concatenates and projects results. We use h=8 heads and d_model=512.\n\n"
                    "Positional encodings use sine and cosine functions of different frequencies: "
                    "PE(pos, 2i) = sin(pos/10000^(2i/d_model)) and PE(pos, 2i+1) = cos(pos/10000^(2i/d_model)). "
                    "This scheme allows the model to attend by relative positions, and can generalize to "
                    "sequence lengths not seen during training. We experimented with learned positional "
                    "embeddings and found nearly identical results, preferring the fixed scheme for its "
                    "generalization properties."
                )
            },
            {
                "section_name": "Sparse TransForge",
                "content": (
                    "Standard self-attention has O(n^2) computational complexity in sequence length n, "
                    "which becomes prohibitive for long sequences. We introduce Sparse TransForge, which "
                    "learns to attend to only a subset of positions at each layer, reducing complexity "
                    "to O(n log n) in practice while retaining most of the representational power.\n\n"
                    "Our sparsity mechanism trains a lightweight gate network that predicts a binary mask "
                    "over the attention matrix. The gate operates on projected key-query pairs and uses "
                    "a straight-through estimator for gradient propagation through the discrete mask. "
                    "During inference, only the top-k% attention scores (k selected per-layer on "
                    "validation) are computed, with the rest zeroed out. This reduces FLOPs dramatically "
                    "for sequences of length 1024+.\n\n"
                    "We further introduce sliding window attention as an alternative sparsity pattern, "
                    "where each token attends only to a window of w nearby tokens plus a small set of "
                    "global tokens. Global tokens (e.g., [CLS], [SEP]) attend to all positions, "
                    "allowing information to flow across the full sequence. This local+global pattern "
                    "has been shown to capture both fine-grained local features and global document-level "
                    "coherence simultaneously.\n\n"
                    "Experiments on documents of length 4096 tokens show Sparse TransForge achieves "
                    "97% of full-attention quality while using only 31% of the compute. The learned "
                    "sparsity masks are interpretable: they reliably zero out padding and syntactically "
                    "unrelated tokens, suggesting the model learns meaningful structural patterns."
                )
            },
            {
                "section_name": "Experiments and Results",
                "content": (
                    "We trained TransForge using the Adam optimizer with a custom learning rate schedule "
                    "featuring a warm-up phase of 4000 steps followed by inverse square root decay. "
                    "Dropout rate was set to 0.1 throughout. Label smoothing of epsilon=0.1 was applied "
                    "during training for regularization. All experiments used 8 NVIDIA A100 GPUs.\n\n"
                    "For machine translation, we used the WMT 2014 English-German dataset (4.5M sentence "
                    "pairs) and English-French (36M pairs). Byte-pair encoding (BPE) with 32K merge "
                    "operations was applied to both language pairs. Our base model achieves BLEU 28.4 "
                    "on EN-DE and 41.0 on EN-FR. The large model (d_model=1024, h=16, 6 encoder+decoder "
                    "layers) achieves BLEU 29.4 on EN-DE, a new state-of-the-art at the time of writing.\n\n"
                    "On document summarization, TransForge encoder-only model fine-tuned on CNN/DailyMail "
                    "achieves ROUGE-1 43.1, ROUGE-2 20.1, ROUGE-L 41.2, outperforming prior LSTM-based "
                    "and pointer-network models. Human evaluation shows generated summaries are preferred "
                    "64% of the time versus baseline systems.\n\n"
                    "Ablation studies vary model depth (2-8 layers), heads (1-16), and d_ff (512-4096). "
                    "Results confirm all three dimensions contribute: removing all but one attention "
                    "head decreases BLEU by 0.9, halving depth decreases by 1.1, and reducing d_ff "
                    "from 2048 to 512 decreases by 0.6. Learned vs. fixed positional encodings differ "
                    "by less than 0.1 BLEU, confirming our design choice."
                )
            }
        ],
        "tables": [
            {
                "table_name": "Model Performance on Machine Translation",
                "headers": ["Model", "EN-DE BLEU", "EN-FR BLEU", "Params (M)", "Train Time (hrs)"],
                "rows": [
                    ["LSTM-2layer", "23.7", "38.1", "65", "72"],
                    ["ConvSeq2Seq", "25.2", "40.5", "105", "48"],
                    ["TransForge-Base", "28.4", "41.0", "65", "12"],
                    ["TransForge-Large", "29.4", "41.8", "213", "22"],
                    ["Sparse-TransForge", "28.9", "41.5", "213", "14"],
                ]
            },
            {
                "table_name": "Ablation: Attention Heads vs BLEU",
                "headers": ["Num Heads", "d_k", "EN-DE BLEU", "Memory (GB)"],
                "rows": [
                    ["1", "512", "27.5", "8.2"],
                    ["2", "256", "27.9", "8.3"],
                    ["4", "128", "28.1", "8.5"],
                    ["8", "64", "28.4", "8.9"],
                    ["16", "32", "28.3", "9.6"],
                ]
            }
        ],
        "figures": [
            {
                "figure_name": "Figure 1: TransForge Architecture",
                "description": (
                    "A detailed diagram showing the full encoder-decoder architecture of TransForge. "
                    "The left half shows the encoder stack with N=6 identical layers, each containing "
                    "a multi-head self-attention sub-layer followed by a feed-forward network, both "
                    "wrapped with residual connections and layer normalization. Input embeddings are "
                    "summed with positional encodings at the bottom. The right half shows the decoder "
                    "stack with an additional cross-attention sub-layer between self-attention and FFN. "
                    "Masking is indicated on the decoder self-attention. The final linear projection "
                    "and softmax are shown at the top outputting probabilities over vocabulary."
                )
            },
            {
                "figure_name": "Figure 2: Attention Visualization",
                "description": (
                    "Attention weight heat maps from TransForge-Large on an English sentence. "
                    "Eight subplots show the 8 attention heads in layer 5. Head 1 shows strong "
                    "diagonal attention (local context), head 3 shows long-range dependencies "
                    "between subject and verb, head 6 shows syntactic dependency patterns aligning "
                    "adjectives with their nouns. Color scale from white (0.0) to dark blue (1.0) "
                    "indicates attention weight magnitude."
                )
            }
        ],
        "references": [
            "Bahdanau, D., Cho, K., Bengio, Y. (2015). Neural machine translation by jointly learning to align and translate. ICLR 2015.",
            "Hochreiter, S., Schmidhuber, J. (1997). Long short-term memory. Neural Computation, 9(8), 1735-1780.",
            "Gehring, J. et al. (2017). Convolutional sequence to sequence learning. ICML 2017.",
            "Luong, M., Pham, H., Manning, C. (2015). Effective approaches to attention-based neural machine translation. EMNLP 2015.",
            "Ba, J., Kiros, J., Hinton, G. (2016). Layer normalization. arXiv:1607.06450.",
            "Srivastava, N. et al. (2014). Dropout: A simple way to prevent neural networks from overfitting. JMLR, 15(1), 1929-1958.",
            "Papineni, K. et al. (2002). BLEU: A method for automatic evaluation of machine translation. ACL 2002.",
            "Devlin, J. et al. (2019). BERT: Pre-training of deep bidirectional transformers for language understanding. NAACL 2019.",
            "Sennrich, R., Haddow, B., Birch, A. (2016). Neural machine translation of rare words with subword units. ACL 2016.",
            "Lin, C. (2004). ROUGE: A package for automatic evaluation of summaries. ACL Workshop 2004."
        ]
    },
    {
        "title": "ContextNet: Bidirectional Contextual Pre-Training for Language Understanding",
        "abstract": (
            "We present ContextNet, a language representation model designed to pre-train deep "
            "bidirectional transformers by conditioning on both left and right context simultaneously. "
            "ContextNet is pre-trained using two unsupervised tasks: Masked Token Prediction (MTP) "
            "and Next Sentence Verification (NSV). Unlike unidirectional language models, ContextNet "
            "representations integrate full bidirectional context from all layers. Fine-tuned on eleven "
            "natural language understanding benchmarks including GLUE, SQuAD v1.1, and SQuAD v2.0, "
            "ContextNet achieves new state-of-the-art on all tasks, improving absolute GLUE score by "
            "7.7 points over prior single-model results. Our analysis shows that pre-training task "
            "design and model depth are the primary factors driving improvement."
        ),
        "authors": ["Jordan Mitchell", "Wei Zhang", "Elena Petrova", "Amir Hassan"],
        "year": 2023,
        "keywords": [
            "pre-training", "bidirectional", "language model", "masked language modeling",
            "fine-tuning", "transfer learning", "GLUE", "question answering"
        ],
        "sections": [
            {
                "section_name": "Introduction",
                "content": (
                    "Language model pre-training has proven highly effective for improving many NLP tasks. "
                    "Approaches such as ELMo use feature-based methods where pre-trained representations "
                    "are used as additional input features. Fine-tuning approaches like GPT instead adapt "
                    "all pre-trained parameters directly on downstream tasks. Both strategies share the "
                    "goal of leveraging large unlabeled text corpora to learn general language representations "
                    "before task-specific supervised training.\n\n"
                    "A major limitation of existing pre-trained representations is that they are "
                    "unidirectional, restricting the context available during pre-training. GPT uses "
                    "a left-to-right architecture where each token attends only to previous tokens. "
                    "ELMo concatenates independently trained left-to-right and right-to-left LSTMs, "
                    "but this shallow concatenation is suboptimal since each direction trains independently.\n\n"
                    "ContextNet addresses this by introducing Masked Token Prediction (MTP): we randomly "
                    "mask 15% of input tokens and train the model to predict the masked tokens using "
                    "full bidirectional context from all surrounding tokens. This forces the model to "
                    "learn rich contextual representations since it cannot simply copy the input. The "
                    "masking scheme is carefully designed: 80% of selected tokens are replaced with [MASK], "
                    "10% with random tokens, and 10% left unchanged.\n\n"
                    "Our second pre-training task, Next Sentence Verification (NSV), trains the model "
                    "to predict whether two input segments are consecutive in the original document. "
                    "This captures inter-sentence coherence, crucial for tasks like question answering "
                    "and natural language inference. Combined with MTP, NSV teaches the model both "
                    "token-level and sentence-level language understanding. Results across 11 benchmarks "
                    "confirm that both tasks contribute meaningfully."
                )
            },
            {
                "section_name": "Pre-Training Tasks",
                "content": (
                    "Masked Token Prediction trains ContextNet as a denoising autoencoder over tokens. "
                    "For each training example, we select 15% of all WordPiece tokens at random. Of the "
                    "selected tokens, 80% are replaced with the [MASK] token, 10% are replaced by a "
                    "random token drawn from the vocabulary, and 10% are left unchanged. The model is "
                    "then trained to predict the original token for all selected positions using cross-"
                    "entropy loss. This mixed strategy is necessary to avoid the model learning a trivial "
                    "solution of always outputting [MASK] at masked positions during fine-tuning, since "
                    "[MASK] never appears in real data.\n\n"
                    "Next Sentence Verification addresses the need for sentence-level representations. "
                    "We construct training examples as pairs of sentences (A, B) where 50% of the time "
                    "B is the genuine next sentence following A in the corpus, and 50% of the time B is "
                    "a randomly selected sentence. A [CLS] token prepended to the input is used to "
                    "classify whether the pair is IsNext or NotNext via a binary classification head. "
                    "This task is trivial for pure language models that lack inter-sentence modeling.\n\n"
                    "Both tasks are trained jointly, summing their losses. We pre-train on BooksCorpus "
                    "(800M words) and English Wikipedia (2500M words), totaling 3.3B words. The corpus "
                    "is tokenized using a WordPiece vocabulary of 30,522 tokens. Training used a maximum "
                    "sequence length of 512 and batch size of 256, run for 1 million steps on 64 TPU "
                    "v3 chips, taking approximately 4 days for the large model.\n\n"
                    "We compare MTP-only, NSV-only, and joint pre-training on the GLUE development set. "
                    "MTP alone achieves 82.4 GLUE score, NSV alone 76.1, and joint training 85.6. This "
                    "large gap confirms that both tasks provide complementary signals. The NSV task "
                    "particularly helps on NLI and multi-sentence tasks (+4.2 over MTP-only on MNLI)."
                )
            },
            {
                "section_name": "Fine-Tuning Procedure",
                "content": (
                    "Fine-tuning ContextNet for downstream tasks requires minimal task-specific "
                    "architectural changes. For single-sentence classification tasks, we feed the "
                    "final hidden state of the [CLS] token into a softmax classification layer. "
                    "For sentence-pair tasks, the same [CLS] representation captures the relationship "
                    "between the two input segments, which are concatenated with a [SEP] separator.\n\n"
                    "For question answering on SQuAD, we treat the question and passage as a sentence "
                    "pair. A span prediction head learns to predict the start and end token positions "
                    "of the answer within the passage. The start logit for token i is the dot product "
                    "of the final hidden state at position i with a learned start vector; similarly for "
                    "end logits. Softmax over all passage positions gives probability distributions, "
                    "and the span (i, j) maximizing P_start(i) * P_end(j) subject to i <= j is selected.\n\n"
                    "Fine-tuning hyperparameters: learning rate 2e-5, batch size 32, max 3 epochs on "
                    "task data with linear learning rate warm-up over 10% of steps followed by linear "
                    "decay. We found these hyperparameters robust across tasks with minor tuning. "
                    "ContextNet-Base fine-tunes in under 1 hour per task on a single GPU.\n\n"
                    "We report results on GLUE (9 tasks), SQuAD v1.1 (span QA), and SQuAD v2.0 (with "
                    "unanswerable questions). For SQuAD v2.0 we add a binary classifier to predict "
                    "answerability before span extraction. ContextNet achieves F1 93.2 on SQuAD v1.1 "
                    "dev and F1 87.6 on SQuAD v2.0 dev, surpassing all published single-model results."
                )
            },
            {
                "section_name": "Analysis and Ablations",
                "content": (
                    "We conduct comprehensive ablation studies to understand the contribution of each "
                    "ContextNet design decision. We vary: (1) pre-training tasks, (2) model size, "
                    "(3) pre-training data volume, and (4) fine-tuning strategy. All ablations use "
                    "a smaller ContextNet-Mini (4 layers, d=256) to reduce compute requirements.\n\n"
                    "Effect of bidirectionality: We compare ContextNet against a unidirectional variant "
                    "where each token attends only to left context. On MNLI development set, the "
                    "bidirectional model achieves 84.3% vs 80.1% for unidirectional, confirming that "
                    "full bidirectional context is critical. The gap is largest on tasks requiring "
                    "coreference and long-range dependency understanding.\n\n"
                    "Effect of model scale: ContextNet-Base (12 layers, d=768, 110M params) achieves "
                    "GLUE 82.1 while ContextNet-Large (24 layers, d=1024, 340M params) achieves 86.7. "
                    "Scaling follows a log-linear trend in our experiments. We also train ContextNet-XL "
                    "(48 layers, d=2048, 1.3B params) which achieves 88.2, though with diminishing "
                    "returns suggesting we may approach the limit of current pre-training corpora.\n\n"
                    "Representation analysis using probing classifiers shows that lower ContextNet layers "
                    "capture syntactic features (POS tags, parse depth) while upper layers encode "
                    "semantic information (coreference, word sense). This layer-wise specialization "
                    "emerges naturally from pre-training without supervision on linguistic tasks."
                )
            }
        ],
        "tables": [
            {
                "table_name": "GLUE Benchmark Results",
                "headers": ["Model", "MNLI", "QQP", "QNLI", "SST-2", "CoLA", "STS-B", "MRPC", "RTE", "Avg"],
                "rows": [
                    ["BiLSTM+ELMo", "76.4", "84.6", "79.8", "90.4", "36.0", "73.3", "84.9", "56.8", "72.8"],
                    ["OpenAI-GPT", "82.1", "70.3", "87.4", "91.3", "45.4", "80.0", "82.3", "56.0", "74.4"],
                    ["ContextNet-Base", "84.3", "71.2", "90.5", "93.5", "52.1", "85.8", "88.9", "66.4", "79.1"],
                    ["ContextNet-Large", "86.7", "72.1", "92.7", "94.9", "60.5", "86.5", "89.3", "70.1", "81.6"],
                ]
            },
            {
                "table_name": "SQuAD Results",
                "headers": ["Model", "SQuAD v1.1 EM", "SQuAD v1.1 F1", "SQuAD v2.0 EM", "SQuAD v2.0 F1"],
                "rows": [
                    ["BiDAF", "67.7", "77.3", "59.8", "62.6"],
                    ["ELMo+BiDAF", "72.1", "81.1", "63.4", "68.9"],
                    ["ContextNet-Base", "80.8", "88.5", "76.3", "79.0"],
                    ["ContextNet-Large", "84.1", "91.1", "80.0", "83.0"],
                    ["ContextNet-Large+ensemble", "87.4", "93.2", "82.1", "87.6"],
                ]
            }
        ],
        "figures": [
            {
                "figure_name": "Figure 1: ContextNet Pre-Training and Fine-Tuning",
                "description": (
                    "A two-panel diagram illustrating pre-training (left) and fine-tuning (right). "
                    "Pre-training shows two training inputs: single sentences for MTP with [MASK] tokens "
                    "highlighted in red, and sentence pairs for NSV with [CLS] and [SEP] tokens. "
                    "The transformer encoder stack processes inputs and output heads are shown: "
                    "T_[MASK] for masked token prediction and C for NSV classification. "
                    "Fine-tuning panel shows the same encoder stack with task-specific output layers "
                    "for classification (single vector from [CLS]), NLI (two sentences), and QA (span)."
                )
            },
            {
                "figure_name": "Figure 2: Effect of Model Size on GLUE Score",
                "description": (
                    "A line chart with model parameter count on the x-axis (log scale, 10M to 1.3B) "
                    "and average GLUE score on the y-axis (74 to 89). Four data points are plotted: "
                    "ContextNet-Mini (10M, 74.2), ContextNet-Small (40M, 77.8), ContextNet-Base (110M, 82.1), "
                    "ContextNet-Large (340M, 86.7). A dashed orange line shows the log-linear fit with "
                    "R^2=0.997, confirming consistent scaling behavior."
                )
            }
        ],
        "references": [
            "Peters, M. et al. (2018). Deep contextualized word representations (ELMo). NAACL 2018.",
            "Radford, A. et al. (2018). Improving language understanding by generative pre-training. OpenAI Blog.",
            "Wang, A. et al. (2018). GLUE: A multi-task benchmark and analysis platform. EMNLP 2018.",
            "Rajpurkar, P. et al. (2016). SQuAD: 100,000+ questions for machine comprehension. EMNLP 2016.",
            "Rajpurkar, P., Jia, R., Liang, P. (2018). Know what you don't know: Unanswerable questions for SQuAD. ACL 2018.",
            "Schuster, M., Nakamura, K. (2012). Japanese and Korean voice search. ICASSP 2012.",
            "Zoph, B., Le, Q. (2017). Neural architecture search with reinforcement learning. ICLR 2017.",
            "Yang, Z. et al. (2019). XLNet: Generalized autoregressive pre-training for language understanding. NeurIPS 2019.",
            "Liu, Y. et al. (2019). RoBERTa: A robustly optimized BERT pre-training approach. arXiv:1907.11692.",
            "Lan, Z. et al. (2020). ALBERT: A lite BERT for self-supervised learning of language representations. ICLR 2020."
        ]
    },
    {
        "title": "MolGraphNet: Multi-Relational Graph Neural Networks for Drug-Target Binding Prediction",
        "abstract": (
            "Drug discovery is a time-intensive process where predicting the binding affinity of small "
            "molecules to protein targets is a critical bottleneck. We present MolGraphNet, a multi-"
            "relational graph neural network that jointly models molecular graph structure and protein "
            "sequence context to predict drug-target binding affinities. MolGraphNet introduces three "
            "novel components: (1) Atom-Bond Relational Message Passing (ABRMP) that distinguishes "
            "bond types during message aggregation, (2) a Protein Sequence Graph Encoder (PSGE) that "
            "constructs residue-level graphs augmented with contact map information, and (3) a "
            "Cross-Modal Attention (CMA) module that learns joint drug-protein representations. "
            "Evaluated on Davis, KIBA, and BindingDB benchmarks, MolGraphNet achieves MSE 0.214, "
            "CI 0.893, and AUC 0.921 respectively, outperforming all prior GNN and CNN-based methods."
        ),
        "authors": ["Ravi Kumar", "Sofia Martinez", "Yuki Tanaka", "Benjamin Adams", "Fatima Al-Rashid"],
        "year": 2024,
        "keywords": [
            "graph neural network", "drug discovery", "molecular graphs", "binding affinity",
            "message passing", "drug-target interaction", "GNN", "protein structure"
        ],
        "sections": [
            {
                "section_name": "Introduction",
                "content": (
                    "Drug discovery requires identifying small molecules that bind selectively to disease-"
                    "relevant protein targets. Traditional experimental assays for measuring binding "
                    "affinity are expensive and slow, motivating computational prediction methods. "
                    "Early approaches used hand-crafted molecular fingerprints (ECFP, MACCS keys) "
                    "combined with classical machine learning, but these struggle to capture complex "
                    "3D structural information and are limited by the expressiveness of feature engineering.\n\n"
                    "Graph neural networks offer a natural representation of molecules as graphs where "
                    "atoms are nodes and bonds are edges, allowing end-to-end learning of molecular "
                    "representations. Prior GNN approaches for drug-target interaction (DTI) prediction "
                    "use message passing to aggregate neighborhood information, but typically treat all "
                    "bond types uniformly or apply simple one-hot encoding without relational structure. "
                    "Furthermore, most methods represent proteins only as flat sequences, ignoring "
                    "known structural contact information.\n\n"
                    "MolGraphNet addresses these limitations through three architectural innovations. "
                    "First, Atom-Bond Relational Message Passing (ABRMP) uses relation-type-specific "
                    "weight matrices during message passing, distinguishing single, double, triple, "
                    "and aromatic bonds. Second, the Protein Sequence Graph Encoder constructs a "
                    "residue-level graph augmented with predicted contact map information from ESMFold, "
                    "capturing both sequential and spatial protein context. Third, Cross-Modal Attention "
                    "learns to align relevant drug substructures with protein binding site residues.\n\n"
                    "We evaluate on three standard benchmarks: Davis (kinase inhibitors, 30,056 drug-"
                    "target pairs), KIBA (68,849 pairs, larger chemical and kinase space), and BindingDB "
                    "(mixed target classes, 100,000+ pairs). MolGraphNet achieves state-of-the-art "
                    "performance on all three, with especially large gains on KIBA (+0.015 CI over "
                    "nearest competitor) attributable to the ABRMP capturing diverse chemistry."
                )
            },
            {
                "section_name": "Methodology",
                "content": (
                    "Atom-Bond Relational Message Passing generalizes standard message passing neural "
                    "networks to multi-relational graphs. Given molecule G=(V,E) with bond type set R, "
                    "the message for atom v at layer l is: m_v^l = SUM_{u in N(v)} W_{r(u,v)}^l * h_u^(l-1) "
                    "where W_{r(u,v)}^l is a relation-specific weight matrix for bond type r(u,v). "
                    "We use four relation types corresponding to single, double, triple, and aromatic bonds. "
                    "Node features include atomic number, degree, hybridization, aromaticity, and formal charge. "
                    "After 3 ABRMP layers, a global readout pools atom embeddings into a molecular fingerprint.\n\n"
                    "The Protein Sequence Graph Encoder first embeds residues using ESM-2 protein language "
                    "model embeddings (640-dimensional). We then construct a residue graph where edges connect "
                    "residues within 8 Angstroms in the predicted 3D structure (from ESMFold) or within "
                    "a window of 5 in primary sequence. Graph attention network (GAT) layers with 4 heads "
                    "process this graph, producing residue-level representations that capture both local "
                    "sequence context and spatial proximity in 3D structure.\n\n"
                    "Cross-Modal Attention (CMA) takes atom embeddings A (N_a x d) and residue embeddings "
                    "P (N_r x d) as inputs and computes cross-attention in both directions: A->P attention "
                    "weights each residue by its relevance to drug atoms, and P->A attention weights each "
                    "atom by its relevance to protein residues. The attended representations are concatenated "
                    "with original embeddings and passed through a joint MLP that outputs binding affinity "
                    "prediction (pKd value). The model is trained with MSE loss plus an auxiliary "
                    "contrastive loss that encourages active compound embeddings to cluster together.\n\n"
                    "We use the RDKit library for molecular graph construction and FeaturizeMol pipeline. "
                    "Training uses Adam optimizer, lr=1e-3, batch size 128, 100 epochs. Random seed "
                    "ensemble of 5 models reduces variance. Data splits follow cold drug (new compounds) "
                    "and cold target (unseen proteins) protocols to evaluate generalization."
                )
            },
            {
                "section_name": "Experiments",
                "content": (
                    "We conduct experiments on three benchmark datasets. Davis contains binding affinity "
                    "measurements (Kd values) between 68 kinase inhibitors and 442 kinases, yielding "
                    "30,056 drug-target pairs. KIBA combines kinase inhibitor bioactivities from "
                    "multiple databases into a unified KIBA score, with 2,111 drugs and 229 targets. "
                    "BindingDB contains experimentally measured binding affinities across diverse "
                    "protein families, which we split into 80/10/10 train/val/test by compound scaffold.\n\n"
                    "Baselines include classical fingerprint methods (Morgan+RF, ECFP+XGBoost), "
                    "1D sequence methods (DeepDTA using CNN on SMILES+sequence), and prior GNN methods "
                    "(AttentionDTA, GraphDTA, DGraphDTA). All baselines are re-run with identical data "
                    "splits to ensure fair comparison. We report Concordance Index (CI), Mean Squared "
                    "Error (MSE), Pearson correlation (r), and for binary classification tasks AUC.\n\n"
                    "MolGraphNet achieves Davis CI=0.893 (vs. DGraphDTA 0.886), MSE=0.214 (vs. 0.232). "
                    "On KIBA: CI=0.913 (vs. 0.891), MSE=0.189 (vs. 0.198). On BindingDB AUC=0.921 "
                    "(vs. 0.908). The gains are statistically significant (Wilcoxon signed-rank test "
                    "p<0.01) for all three benchmarks. Ablation removing ABRMP (using uniform message "
                    "passing) reduces Davis CI by 0.012, removing PSGE contact map by 0.008, and "
                    "removing CMA by 0.015, confirming each component contributes.\n\n"
                    "Interpretability analysis: CMA attention weights highlight known pharmacophore "
                    "features in active compounds. For kinase inhibitors, high-attention atoms consistently "
                    "correspond to hinge-binding heterocycles and DFG-loop-interacting groups, validating "
                    "that the model learns chemically meaningful patterns aligned with medicinal chemistry "
                    "knowledge."
                )
            },
            {
                "section_name": "Related Work and Discussion",
                "content": (
                    "Graph neural networks for molecular property prediction were pioneered by Duvenaud "
                    "et al. (2015) with circular fingerprint GNNs, subsequently improved by MPNN "
                    "(Gilmer et al., 2017) which established the message passing framework. SchNet and "
                    "DimeNet incorporate 3D geometric information for quantum property prediction. "
                    "For DTI specifically, DeepDTA (Ozturk et al., 2018) applied CNNs to SMILES and "
                    "protein sequences; GraphDTA (Nguyen et al., 2021) introduced GNNs for the drug "
                    "representation while keeping sequence-based protein encoding.\n\n"
                    "MolGraphNet differs from GraphDTA by introducing relational message passing (vs. "
                    "uniform GCN/GAT), structural protein encoding via contact maps (vs. sequence-only), "
                    "and bidirectional cross-modal attention (vs. simple concatenation). The combination "
                    "of these three components is the key to our performance gain. Future work will "
                    "explore incorporating AlphaFold2 predicted structures for proteins lacking "
                    "experimental structures, and extending to protein-protein interaction prediction.\n\n"
                    "Limitations: MolGraphNet requires predicted protein structures which adds pipeline "
                    "complexity and inference time. The model performs best for kinases and may generalize "
                    "less well to GPCRs and ion channels which have less training data. Large covalent "
                    "ligands and PROTACs are underrepresented in training data, limiting applicability "
                    "to those drug modalities. We will address these gaps in future dataset curation.\n\n"
                    "The drug discovery pipeline can be substantially accelerated using MolGraphNet "
                    "for virtual screening. In a retrospective validation, we screened 1.5 million "
                    "compounds from ZINC against EGFR, retrieving 87% of known actives in the top 1% "
                    "of ranked compounds (vs. 62% for ECFP+RF baseline). Prospective wet-lab validation "
                    "of top-100 predictions yielded 23 confirmed actives (IC50 < 1 uM), a 23% hit rate "
                    "compared to typical 1-5% in HTS campaigns."
                )
            }
        ],
        "tables": [
            {
                "table_name": "Benchmark Comparison: Davis and KIBA",
                "headers": ["Method", "Davis CI", "Davis MSE", "KIBA CI", "KIBA MSE"],
                "rows": [
                    ["Morgan+RF", "0.779", "0.614", "0.782", "0.571"],
                    ["DeepDTA (CNN)", "0.878", "0.261", "0.863", "0.194"],
                    ["AttentionDTA", "0.882", "0.254", "0.867", "0.192"],
                    ["GraphDTA (GIN)", "0.884", "0.241", "0.878", "0.198"],
                    ["DGraphDTA", "0.886", "0.232", "0.891", "0.195"],
                    ["MolGraphNet (ours)", "0.893", "0.214", "0.913", "0.189"],
                ]
            },
            {
                "table_name": "Ablation Study on Davis Dataset",
                "headers": ["Model Variant", "CI", "MSE", "Pearson r"],
                "rows": [
                    ["MolGraphNet (full)", "0.893", "0.214", "0.881"],
                    ["w/o ABRMP (uniform MP)", "0.881", "0.228", "0.869"],
                    ["w/o PSGE contact map", "0.885", "0.221", "0.874"],
                    ["w/o CMA (concat only)", "0.878", "0.234", "0.862"],
                    ["w/o ESM-2 embeddings", "0.871", "0.249", "0.855"],
                ]
            },
            {
                "table_name": "Virtual Screening Performance on EGFR",
                "headers": ["Method", "EF@1%", "EF@5%", "AUC", "Hit Rate @100"],
                "rows": [
                    ["Random", "1.00", "1.00", "0.500", "0.01"],
                    ["ECFP4+RF", "18.4", "12.1", "0.812", "0.07"],
                    ["DeepDTA", "34.2", "22.7", "0.891", "0.14"],
                    ["MolGraphNet", "51.6", "38.4", "0.952", "0.23"],
                ]
            }
        ],
        "figures": [
            {
                "figure_name": "Figure 1: MolGraphNet Architecture",
                "description": (
                    "A detailed architecture diagram showing the three main components of MolGraphNet. "
                    "On the left, a molecular graph of a kinase inhibitor with atoms as colored circles "
                    "(C=grey, N=blue, O=red) and bonds as edges (single=thin, double=thick, aromatic=dashed). "
                    "Three ABRMP layers process the molecule graph, each showing four separate weight "
                    "matrices W_single, W_double, W_triple, W_aromatic combining into updated atom "
                    "representations. A global sum pooling produces the drug embedding vector. "
                    "In the center, the protein structure contact map is shown as a triangular heat map "
                    "of pairwise residue distances, feeding into the PSGE alongside ESM-2 embeddings. "
                    "On the right, the CMA cross-attention module shows bidirectional attention arrows "
                    "between drug atoms and protein residues, producing the final joint representation "
                    "fed to the binding affinity prediction MLP."
                )
            },
            {
                "figure_name": "Figure 2: CMA Attention Visualization for EGFR Inhibitor",
                "description": (
                    "An interpretability visualization showing a known EGFR inhibitor (erlotinib analogue) "
                    "with atom-level attention weights from CMA shown as circle radius and color "
                    "(blue=low, red=high). The quinazoline scaffold and acetylene linker atoms show "
                    "highest attention (red), consistent with known hinge-binding pharmacophore. "
                    "The corresponding protein binding site residues with high attention from P->A "
                    "direction are labeled: Met793 (hinge), Thr854 (gatekeeper), and Asp855 (DFG). "
                    "This aligns with crystallographic evidence and medicinal chemistry SAR knowledge."
                )
            }
        ],
        "references": [
            "Duvenaud, D. et al. (2015). Convolutional networks on graphs for learning molecular fingerprints. NeurIPS 2015.",
            "Gilmer, J. et al. (2017). Neural message passing for quantum chemistry. ICML 2017.",
            "Ozturk, H., Ozgur, A., Ozkirimli, E. (2018). DeepDTA: Deep drug-target binding affinity prediction. Bioinformatics.",
            "Nguyen, T. et al. (2021). GraphDTA: Predicting drug-target binding affinity with graph neural networks. Bioinformatics.",
            "Lin, Z. et al. (2022). Evolutionary-scale prediction of atomic-level protein structure with a language model. Science.",
            "Jumper, J. et al. (2021). Highly accurate protein structure prediction with AlphaFold. Nature.",
            "Davis, M. et al. (2011). Comprehensive analysis of kinase inhibitor selectivity. Nature Biotechnology.",
            "Tang, J. et al. (2014). Making sense of large-scale kinase inhibitor bioactivity data sets. JCIM.",
            "Veličković, P. et al. (2018). Graph attention networks. ICLR 2018.",
            "Xu, K. et al. (2019). How powerful are graph neural networks? ICLR 2019.",
            "Irwin, J., Shoichet, B. (2005). ZINC - A free database of commercially available compounds. JCIM.",
            "Landrum, G. (2013). RDKit: Open-source cheminformatics. GitHub."
        ]
    }
]


def get_sample_papers():
    """Return the list of synthetic sample papers."""
    return SAMPLE_PAPERS

