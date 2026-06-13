"""Synthetic research paper data for the Agentic Multi-RAG demo."""

SAMPLE_PAPERS = [
    {
        "id": "paper_001",
        "title": "Attention Is All You Need",
        "authors": ["Ashish Vaswani", "Noam Shazeer", "Niki Parmar", "Jakob Uszkoreit"],
        "year": 2017,
        "venue": "NeurIPS",
        "abstract": (
            "The dominant sequence transduction models are based on complex recurrent or convolutional neural "
            "networks that include an encoder and a decoder. The best performing models also connect the encoder "
            "and decoder through an attention mechanism. We propose a new simple network architecture, the "
            "Transformer, based solely on attention mechanisms, dispensing with recurrence and convolutions entirely. "
            "Experiments on two machine translation tasks show these models to be superior in quality while being "
            "more parallelizable and requiring significantly less time to train."
        ),
        "sections": {
            "introduction": (
                "Recurrent neural networks, long short-term memory and gated recurrent neural networks in particular, "
                "have been firmly established as state of the art approaches in sequence modeling and transduction "
                "problems. Numerous efforts have since continued to push the boundaries of recurrent language models "
                "and encoder-decoder architectures. Recurrent models typically factor computation along the symbol "
                "positions of the input and output sequences. The Transformer avoids recurrence entirely and instead "
                "relies entirely on an attention mechanism to draw global dependencies between input and output."
            ),
            "methodology": (
                "The Transformer follows an encoder-decoder structure using stacked self-attention and point-wise, "
                "fully connected layers for both the encoder and decoder. The encoder maps an input sequence of symbol "
                "representations to a sequence of continuous representations. The decoder then generates an output "
                "sequence of symbols one element at a time. "
                "Multi-Head Attention allows the model to jointly attend to information from different representation "
                "subspaces at different positions. With a single attention head, averaging inhibits this. "
                "MultiHead(Q, K, V) = Concat(head_1, ..., head_h) * W_O where head_i = Attention(Q*W_i_Q, K*W_i_K, V*W_i_V). "
                "The Transformer uses scaled dot-product attention: Attention(Q, K, V) = softmax(QK^T / sqrt(d_k)) * V. "
                "Positional encoding is added to the input embeddings to inject sequence order information since the "
                "model contains no recurrence or convolution."
            ),
            "results": (
                "The Transformer achieves 28.4 BLEU on WMT 2014 English-to-German translation, improving over the "
                "best previously reported results by over 2 BLEU. On WMT 2014 English-to-French translation, the "
                "model achieves 41.0 BLEU, outperforming all previous single models at less than 1/4 the training cost."
            ),
            "conclusion": (
                "In this work, we presented the Transformer, the first sequence transduction model based entirely on "
                "attention, replacing the recurrent layers most commonly used in encoder-decoder architectures with "
                "multi-headed self-attention. The Transformer can be trained significantly faster than architectures "
                "based on recurrent or convolutional layers. We achieved new state of the art on English-to-German "
                "and English-to-French translation tasks."
            ),
        },
        "tables": [
            {
                "id": "table_001_1",
                "caption": "Transformer model architecture hyperparameters",
                "data": (
                    "| Model       | d_model | d_ff  | h  | d_k | d_v | N  | P_drop | Train Steps |\n"
                    "|-------------|---------|-------|----|-----|-----|----|--------|-------------|\n"
                    "| Base model  | 512     | 2048  | 8  | 64  | 64  | 6  | 0.1    | 100K        |\n"
                    "| Big model   | 1024    | 4096  | 16 | 64  | 64  | 6  | 0.3    | 300K        |"
                ),
            },
            {
                "id": "table_001_2",
                "caption": "BLEU scores on WMT 2014 machine translation",
                "data": (
                    "| Model                      | EN-DE BLEU | EN-FR BLEU | Training Cost (FLOPs) |\n"
                    "|----------------------------|------------|------------|-----------------------|\n"
                    "| ByteNet                    | 23.75      | -          | -                     |\n"
                    "| Deep-Att + PosUnk          | -          | 39.2       | 1.0e+20               |\n"
                    "| Transformer (base)         | 27.3       | 38.1       | 3.3e+18               |\n"
                    "| Transformer (big)          | 28.4       | 41.0       | 2.3e+19               |"
                ),
            },
        ],
        "figures": [
            {
                "id": "fig_001_1",
                "caption": "The Transformer model architecture",
                "description": (
                    "Figure showing the encoder-decoder architecture of the Transformer. The left side shows "
                    "the encoder with multi-head attention and feed-forward layers. The right side shows the "
                    "decoder with masked multi-head attention, encoder-decoder attention, and feed-forward layers. "
                    "Both use residual connections around each sub-layer followed by layer normalization. "
                    "N=6 stacked layers are used in both encoder and decoder."
                ),
            },
            {
                "id": "fig_001_2",
                "caption": "Scaled Dot-Product Attention and Multi-Head Attention diagrams",
                "description": (
                    "Left diagram shows Scaled Dot-Product Attention: queries and keys of dimension d_k are "
                    "dot-multiplied, divided by sqrt(d_k), passed through softmax to get weights on values. "
                    "Right diagram shows Multi-Head Attention running h attention functions in parallel, "
                    "then concatenating and projecting the results."
                ),
            },
        ],
        "references": [
            "LeCun et al. (2015) - Deep learning",
            "Bahdanau et al. (2015) - Neural machine translation by jointly learning to align and translate",
            "Hochreiter & Schmidhuber (1997) - Long short-term memory",
        ],
        "concepts": ["Transformer", "self-attention", "multi-head attention", "positional encoding",
                     "encoder-decoder", "machine translation", "BLEU score"],
        "methods": ["scaled dot-product attention", "multi-head attention", "positional encoding",
                    "layer normalization", "residual connections"],
        "datasets": ["WMT 2014 English-German", "WMT 2014 English-French"],
    },
    {
        "id": "paper_002",
        "title": "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding",
        "authors": ["Jacob Devlin", "Ming-Wei Chang", "Kenton Lee", "Kristina Toutanova"],
        "year": 2019,
        "venue": "NAACL",
        "abstract": (
            "We introduce a new language representation model called BERT, which stands for Bidirectional Encoder "
            "Representations from Transformers. Unlike recent language representation models, BERT is designed to "
            "pre-train deep bidirectional representations from unlabeled text by jointly conditioning on both left "
            "and right context in all layers. As a result, the pre-trained BERT model can be fine-tuned with just "
            "one additional output layer to create state-of-the-art models for a wide range of tasks."
        ),
        "sections": {
            "introduction": (
                "Language model pre-training has been shown to be effective for improving many natural language "
                "processing tasks. These include sentence-level tasks such as natural language inference and "
                "paraphrasing, as well as token-level tasks such as named entity recognition and question answering. "
                "There are two existing strategies for applying pre-trained language representations to downstream "
                "tasks: feature-based and fine-tuning. BERT alleviates the previously mentioned unidirectionality "
                "constraint by using a Masked Language Model (MLM) pre-training objective."
            ),
            "methodology": (
                "BERT's model architecture is a multi-layer bidirectional Transformer encoder. The number of layers "
                "is denoted as L, the hidden size as H, and the number of self-attention heads as A. "
                "BERT_BASE has L=12, H=768, A=12 with 110M parameters. "
                "BERT_LARGE has L=24, H=1024, A=16 with 340M parameters. "
                "Pre-training uses two unsupervised tasks: Masked LM (MLM) where 15% of tokens are randomly masked "
                "and the model predicts them, and Next Sentence Prediction (NSP) where the model predicts if two "
                "sentences are consecutive. Input representation combines token embeddings, segment embeddings, and "
                "position embeddings. Fine-tuning is straightforward - BERT is initialized with pre-trained weights "
                "and all parameters are fine-tuned using labeled data from downstream tasks."
            ),
            "results": (
                "BERT obtains new state-of-the-art results on eleven NLP tasks. On GLUE benchmark, BERT_LARGE "
                "achieves 80.5%, outperforming the previous best by 7.7%. On SQuAD v1.1, BERT achieves 93.2 F1 "
                "outperforming the top human performance of 91.2. On SQuAD v2.0, BERT achieves 83.1 F1. "
                "On SWAG dataset, BERT_LARGE achieves 86.3% accuracy."
            ),
            "conclusion": (
                "We have presented BERT, a new language representation model. BERT advances the state of the art "
                "for eleven NLP benchmarks. The key takeaway from BERT is that bidirectional pre-training is "
                "critically important. BERT uses the Transformer encoder while GPT uses the Transformer decoder. "
                "BERT differs from ELMo in that ELMo concatenates independently trained left-to-right and "
                "right-to-left LSTMs, while BERT conditions on both directions simultaneously."
            ),
        },
        "tables": [
            {
                "id": "table_002_1",
                "caption": "BERT model size comparison",
                "data": (
                    "| Model       | Layers (L) | Hidden (H) | Attention Heads (A) | Parameters |\n"
                    "|-------------|------------|------------|---------------------|------------|\n"
                    "| BERT_BASE   | 12         | 768        | 12                  | 110M       |\n"
                    "| BERT_LARGE  | 24         | 1024       | 16                  | 340M       |\n"
                    "| GPT (OpenAI)| 12         | 768        | 12                  | 117M       |\n"
                    "| ELMo        | 2          | 512        | -                   | 94M        |"
                ),
            },
            {
                "id": "table_002_2",
                "caption": "GLUE benchmark results",
                "data": (
                    "| System          | MNLI | QQP  | QNLI | SST-2 | CoLA | STS-B | MRPC | RTE  | Average |\n"
                    "|-----------------|------|------|------|-------|------|-------|------|------|---------|\n"
                    "| BERT_LARGE      | 86.7 | 72.1 | 92.7 | 94.9  | 60.5 | 86.5  | 89.3 | 70.1 | 80.5    |\n"
                    "| BERT_BASE       | 84.6 | 71.2 | 90.5 | 93.5  | 52.1 | 85.8  | 88.9 | 66.4 | 78.3    |\n"
                    "| OpenAI GPT      | 82.1 | 70.3 | 87.4 | 91.3  | 45.4 | 80.0  | 82.3 | 56.0 | 72.8    |"
                ),
            },
        ],
        "figures": [
            {
                "id": "fig_002_1",
                "caption": "BERT pre-training and fine-tuning procedures",
                "description": (
                    "Diagram showing BERT's two-stage approach. Pre-training (left): unlabeled text from BooksCorpus "
                    "and Wikipedia is fed into BERT with masked tokens and next sentence pairs. Fine-tuning (right): "
                    "the pre-trained BERT model is fine-tuned with labeled data for specific tasks including "
                    "sentence classification, sentence pair tasks, question answering, and NER."
                ),
            },
        ],
        "references": [
            "Vaswani et al. (2017) - Attention is all you need",
            "Peters et al. (2018) - Deep contextualized word representations (ELMo)",
            "Radford et al. (2018) - Improving language understanding by generative pre-training (GPT)",
        ],
        "concepts": ["BERT", "bidirectional transformer", "masked language model", "next sentence prediction",
                     "pre-training", "fine-tuning", "transfer learning", "NLP"],
        "methods": ["masked language modeling", "next sentence prediction", "fine-tuning",
                    "WordPiece tokenization", "segment embeddings"],
        "datasets": ["BooksCorpus", "Wikipedia", "GLUE", "SQuAD v1.1", "SQuAD v2.0", "SWAG"],
    },
    {
        "id": "paper_003",
        "title": "GPT-4 Technical Report",
        "authors": ["OpenAI"],
        "year": 2023,
        "venue": "arXiv",
        "abstract": (
            "We report the development of GPT-4, a large-scale multimodal model which can accept image and text "
            "inputs and produce text outputs. Although less capable than humans in many real-world scenarios, "
            "GPT-4 exhibits human-level performance on various professional and academic benchmarks, including "
            "passing a simulated bar exam with a score around the top 10% of test takers. GPT-4 is a Transformer-based "
            "model pre-trained to predict the next token in a document. The post-training alignment process results "
            "in improved performance on measures of factuality and adherence to desired behavior."
        ),
        "sections": {
            "introduction": (
                "This technical report presents GPT-4, a large multimodal model capable of processing image and "
                "text inputs and producing text outputs. GPT-4 was trained using publicly available data as well as "
                "data licensed from third-party providers. GPT-4 incorporates an additional safety reward signal "
                "during RLHF fine-tuning to reduce harmful outputs. The model demonstrates remarkable capabilities "
                "across diverse domains including mathematics, coding, vision, medicine, law, and psychology."
            ),
            "methodology": (
                "GPT-4 is a large-scale Transformer model trained using a combination of supervised learning and "
                "reinforcement learning from human feedback (RLHF). The architecture uses decoder-only Transformer "
                "blocks. GPT-4 accepts images as inputs by encoding them using a vision encoder, enabling multimodal "
                "capabilities. The model is fine-tuned using RLHF with human trainers providing comparisons between "
                "different model outputs. GPT-4 uses chain-of-thought reasoning for complex problem solving. "
                "The model supports a context window of 32,768 tokens in the standard version. "
                "Compared to GPT-3.5, GPT-4 significantly reduces hallucinations and shows improved factual accuracy."
            ),
            "results": (
                "GPT-4 outperforms ChatGPT by a large margin on various benchmarks. On the Uniform Bar Exam, "
                "GPT-4 scores ~298/400 (90th percentile) versus GPT-3.5 at ~213/400 (10th percentile). "
                "On MMLU (Massive Multitask Language Understanding), GPT-4 achieves 86.4% vs GPT-3.5 at 70.0%. "
                "On HumanEval coding benchmark, GPT-4 achieves 67.0% vs GPT-3.5 at 48.1%. "
                "GPT-4 demonstrates vision understanding capabilities, scoring 77.2% on VQA (visual question answering)."
            ),
            "conclusion": (
                "GPT-4 is a large multimodal model with broad capabilities across text and vision tasks. It shows "
                "impressive performance across a wide range of benchmarks and real-world tasks. Key improvements "
                "over GPT-3.5 include multimodal inputs, longer context, reduced hallucinations, and better "
                "instruction following through RLHF. GPT-4 builds upon the Transformer architecture introduced by "
                "Vaswani et al. (2017) and extends the GPT line of models with significantly scaled parameters "
                "and multimodal capabilities."
            ),
        },
        "tables": [
            {
                "id": "table_003_1",
                "caption": "GPT-4 performance on academic benchmarks",
                "data": (
                    "| Benchmark          | GPT-4   | GPT-3.5 | Human  |\n"
                    "|--------------------|---------|---------|--------|\n"
                    "| Uniform Bar Exam   | 90th %  | 10th %  | ~50th% |\n"
                    "| LSAT               | 88th %  | 40th %  | -      |\n"
                    "| SAT Math           | 89th %  | 70th %  | -      |\n"
                    "| MMLU               | 86.4%   | 70.0%   | 89.8%  |\n"
                    "| HumanEval          | 67.0%   | 48.1%   | -      |\n"
                    "| VQA (vision)       | 77.2%   | -       | -      |"
                ),
            },
        ],
        "figures": [
            {
                "id": "fig_003_1",
                "caption": "GPT-4 multimodal architecture overview",
                "description": (
                    "Diagram illustrating GPT-4's multimodal pipeline. Images are encoded by a vision encoder "
                    "(similar to CLIP) and projected into the language model token space. Text tokens and image "
                    "tokens are concatenated and fed into the decoder-only Transformer. The RLHF pipeline shows "
                    "human trainers providing preference data, a reward model trained on preferences, and the "
                    "language model fine-tuned via PPO to maximize the reward signal."
                ),
            },
        ],
        "references": [
            "Vaswani et al. (2017) - Attention is all you need",
            "Devlin et al. (2019) - BERT: Pre-training of deep bidirectional transformers",
            "Radford et al. (2019) - Language models are unsupervised multitask learners (GPT-2)",
            "Brown et al. (2020) - Language models are few-shot learners (GPT-3)",
            "Ouyang et al. (2022) - Training language models to follow instructions with human feedback (InstructGPT)",
        ],
        "concepts": ["GPT-4", "multimodal", "RLHF", "large language model", "chain-of-thought",
                     "vision encoder", "decoder-only transformer", "instruction following"],
        "methods": ["RLHF", "PPO", "vision encoding", "chain-of-thought prompting",
                    "supervised fine-tuning", "next token prediction"],
        "datasets": ["MMLU", "HumanEval", "VQA", "Uniform Bar Exam", "LSAT"],
    },
]


def get_all_papers():
    return SAMPLE_PAPERS


def get_paper_by_id(paper_id: str):
    for paper in SAMPLE_PAPERS:
        if paper["id"] == paper_id:
            return paper
    return None
