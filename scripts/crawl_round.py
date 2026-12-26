"""
Ingenuity Commons — Bidirectional Incremental OpenAlex Crawler (AI + Cybersecurity Focus)
=========================================================================================
Executes ONE clean, Append-Only bidirectional crawl round alternating between:
  1. Cybersecurity (网络空间安全)
  2. Computing & AI (starting directly from Round 10 highest-cited AI frontier)

For each highest-cited seed/frontier node selected in the round:
  - BACKWARD (向前追溯): fetches referenced_works, keeps Top 6 highest-cited ancestors (year <= child_year)
  - FORWARD  (向后延伸): queries OpenAlex filter=cites:<OA_ID>&sort=cited_by_count:desc, keeps Top 6 highest-cited descendants (year >= parent_year)
  (Strictly 5–10 highest-cited knowledge nodes per layer!)

Appends new nodes/edges strictly to atlas/shards/*.jsonl, rebuilds index + docs/index.html
via scripts/render_explorer.py, and verifies with scripts/verify_pr.py.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ATLAS_DIR = os.path.join(REPO_ROOT, "atlas")
SHARDS_DIR = os.path.join(ATLAS_DIR, "shards")
HISTORY_PATH = os.path.join(ATLAS_DIR, "crawl_history.jsonl")
RENDER_SCRIPT = os.path.join(REPO_ROOT, "scripts", "render_explorer.py")
VERIFY_SCRIPT = os.path.join(REPO_ROOT, "scripts", "verify_pr.py")

HEADERS = {"User-Agent": "IngenuityCommonsAtlas/0.3 (https://triza.cn; mailto:liuwy@zgclab.edu.cn)"}

# Balanced 8-domain Ideational Sparks rotation (prioritizing thin high-impact domains!)
DOMAIN_ROTATION = [
    (
        "Hardware",
        [
            ("10.1109/JSSC.1974.1050511", "Design of Ion-Implanted MOSFET's with Very Small Physical Dimensions (Dennard Scaling 1974)"),
            ("10.1145/641914.641917", "The Case for the Reduced Instruction Set Computer (Patterson & Ditzel RISC 1980)"),
            ("10.1147/rd.111.0025", "An Efficient Algorithm for Exploiting Multiple Arithmetic Units (Tomasulo 1967)"),
            ("10.1109/16.887014", "FinFET — A Self-Aligned Double-Gate MOSFET Scalable to 20 nm (Hisamoto, Hu et al. IEEE TED 2000)"),
            ("10.1109/MC.1982.1653825", "Why Systolic Architectures? (H. T. Kung 1982)"),
            ("10.1145/3079856.3080246", "In-Datacenter Performance Analysis of a Tensor Processing Unit (TPU, Jouppi et al. ISCA 2017)"),
            ("10.1038/s41586-019-1666-5", "Quantum Supremacy Using a Programmable Superconducting Processor (Sycamore, Arute et al. Nature 2019)"),
            ("10.1109/MM.2018.112130359", "Loihi: A Neuromorphic Manycore Processor with On-Chip Learning (Davies et al. IEEE Micro 2018)"),
            ("10.1126/science.1254642", "A Million Spiking-Neuron Integrated Circuit with a Scalable Communication Network (TrueNorth, Merolla et al. Science 2014)"),
            ("10.1145/1365490.1365500", "Scalable Parallel Programming with CUDA (Nickolls et al. 2008)"),
            ("10.1109/JSSC.2016.2616357", "Eyeriss: An Energy-Efficient Reconfigurable Accelerator for Deep Convolutional Neural Networks (Chen et al. 2017)"),
            ("10.1145/3173162.3177156", "A New Golden Age for Computer Architecture (Hennessy & Patterson Turing Lecture 2019)"),
            ("10.1109/PROC.1965.3679", "Cramming More Components onto Integrated Circuits (Moore's Law 1965)"),
            ("10.1109/EE.1948.6444089", "The Transistor, A Semi-Conductor Triode (Bardeen & Brattain 1948)"),
            ("10.1038/s41586-024-08449-y", "Quantum Error Correction Below the Surface Code Threshold (Google Willow, Nature 2024/2025)"),
        ],
    ),
    (
        "Physics",
        [
            ("10.1103/PhysicsPhysiqueFizika.1.195", "On the Einstein Podolsky Rosen Paradox (Bell's Inequality, J. S. Bell 1964)"),
            ("10.1103/PhysRev.108.1175", "Theory of Superconductivity (BCS Theory, Bardeen, Cooper, Schrieffer 1957)"),
            ("10.1103/PhysRevLett.13.508", "Broken Symmetries and the Masses of Gauge Bosons (Peter Higgs 1964)"),
            ("10.1007/BF02650179", "Simulating Physics with Computers (Richard Feynman 1982)"),
            ("10.1137/S0097539795293172", "Polynomial-Time Algorithms for Prime Factorization and Discrete Logarithms on a Quantum Computer (Peter Shor 1997)"),
            ("10.1016/S0003-4916(02)00018-0", "Fault-Tolerant Quantum Computation by Anyons (Kitaev Toric Code 2003)"),
            ("10.1103/PhysRevA.86.032324", "Surface Codes: Towards Practical Large-Scale Quantum Computation (Fowler et al. 2012)"),
            ("10.1126/science.1102896", "Electric Field Effect in Atomically Thin Carbon Films (Graphene, Novoselov & Geim Science 2004)"),
            ("10.1103/PhysRevLett.116.061102", "Observation of Gravitational Waves from a Binary Black Hole Merger (LIGO PRL 2016)"),
            ("10.3847/2041-8213/ab0ec7", "First M87 Event Horizon Telescope Results I: The Shadow of the Supermassive Black Hole (EHT 2019)"),
            ("10.1103/RevModPhys.82.3045", "Colloquium: Topological Insulators (Hasan & Kane 2010)"),
            ("10.1016/j.jcp.2018.10.045", "Physics-Informed Neural Networks (PINNs, Raissi, Perdikaris, Karniadakis 2019)"),
            ("10.1103/PhysRevLett.70.1895", "Teleporting an Unknown Quantum State via Dual Classical and EPR Channels (Bennett et al. 1993)"),
            ("10.1103/PhysRevLett.49.1804", "Experimental Test of Bell's Inequalities Using Time-Varying Analyzers (Alain Aspect 1982)"),
            ("10.1007/BF01303701", "Possible High Tc Superconductivity in the Ba-La-Cu-O System (Bednorz & Müller 1986)"),
        ],
    ),
    (
        "Math & GameTheory",
        [
            ("10.1002/j.1538-7305.1948.tb01338.x", "A Mathematical Theory of Communication (Claude Shannon 1948)"),
            ("10.1073/pnas.36.1.48", "Equilibrium Points in N-Person Games (John Nash 1950)"),
            ("10.1063/1.1699114", "Equation of State Calculations by Fast Computing Machines (Metropolis MCMC 1953)"),
            ("10.1090/S0025-5718-1965-0178586-1", "An Algorithm for the Machine Calculation of Complex Fourier Series (Cooley-Tukey FFT 1965)"),
            ("10.1115/1.3662552", "A New Approach to Linear Filtering and Prediction Problems (Kalman Filter 1960)"),
            ("10.1126/science.286.5439.509", "Emergence of Scaling in Random Networks (Barabási & Albert Science 1999)"),
            ("10.1038/30918", "Collective Dynamics of Small-World Networks (Watts & Strogatz Nature 1998)"),
            ("10.1109/TIT.2005.862083", "Robust Uncertainty Principles: Exact Signal Reconstruction (Compressed Sensing, Candès-Romberg-Tao 2006)"),
            ("10.1109/TIT.2006.871582", "Compressed Sensing (David Donoho 2006)"),
            ("10.1093/biomet/82.4.669", "Causal Diagrams for Empirical Research (Judea Pearl 1995)"),
            ("10.1111/j.1540-6261.1961.tb02789.x", "Counterspeculation, Auctions, and Competitive Sealed Tenders (Vickrey Auction 1961)"),
            ("10.1086/256963", "A Difficulty in the Concept of Social Welfare (Arrow's Impossibility Theorem 1950)"),
            ("10.1109/TIT.1968.1054106", "Three Approaches to the Quantitative Definition of Information (Kolmogorov Complexity 1968)"),
            ("10.1145/800157.805047", "The Complexity of Theorem-Proving Procedures (Cook-Levin Theorem 1971)"),
            ("10.1007/978-1-4684-2001-2_9", "Reducibility Among Combinatorial Problems (Karp 21 NP-Complete Problems 1972)"),
        ],
    ),
    (
        "Systems & Standards",
        [
            ("10.1109/TCOM.1974.1092259", "A Protocol for Packet Network Intercommunication (Cerf & Kahn TCP/IP 1974)"),
            ("10.1145/359545.359563", "Time, Clocks, and the Ordering of Events in a Distributed System (Leslie Lamport 1978)"),
            ("10.1145/279227.279229", "The Part-Time Parliament (Lamport Paxos 1998)"),
            ("10.1145/1327452.1327492", "MapReduce: Simplified Data Processing on Large Clusters (Dean & Ghemawat 2008)"),
            ("10.1145/945445.945450", "The Google File System (Ghemawat, Gobioff, Leung SOSP 2003)"),
            ("10.1145/1294261.1294281", "Dynamo: Amazon's Highly Available Key-Value Store (DeCandia et al. SOSP 2007)"),
            ("10.1145/2491245", "Spanner: Google's Globally-Distributed Database (Corbett et al. 2013)"),
            ("10.1145/2741948.2741964", "Large-Scale Cluster Management at Google with Borg (Verma et al. EuroSys 2015)"),
            ("10.1145/361011.361061", "The UNIX Time-Sharing System (Ritchie & Thompson 1974)"),
            ("10.1145/564585.564601", "Brewer's Conjecture and the Feasibility of Consistent, Available, Partition-Tolerant Web Services (CAP, Gilbert & Lynch 2002)"),
            ("10.1145/571637.571640", "Practical Byzantine Fault Tolerance and Proactive Recovery (PBFT, Castro & Liskov 2002)"),
            ("10.1145/3098822.3098842", "The QUIC Transport Protocol: Design and Internet-Scale Deployment (Langley et al. SIGCOMM 2017)"),
            ("10.1145/55482.55495", "Development of the Domain Name System (Paul Mockapetris SIGCOMM 1988)"),
            ("10.14778/1920841.1920886", "Dremel: Interactive Analysis of Web-Scale Datasets (Melnik et al. VLDB 2010 — Parquet ancestor!)"),
            ("10.1145/2934664", "Apache Spark: A Unified Engine for Big Data Processing (Zaharia et al. CACM 2016)"),
        ],
    ),
    (
        "Biology & Med",
        [
            ("10.1038/171737a0", "Molecular Structure of Nucleic Acids: A Structure for Deoxyribose Nucleic Acid (Watson & Crick 1953)"),
            ("10.1073/pnas.74.12.5463", "DNA Sequencing with Chain-Terminating Inhibitors (Fred Sanger 1977)"),
            ("10.1038/35057062", "Initial Sequencing and Analysis of the Human Genome (Human Genome Project, Lander et al. Nature 2001)"),
            ("10.1016/j.cell.2006.07.024", "Induction of Pluripotent Stem Cells from Mouse Embryonic and Adult Fibroblast Cultures (Yamanaka iPSC 2006)"),
            ("10.1126/science.1225829", "A Programmable Dual-RNA-Guided DNA Endonuclease in Adaptive Bacterial Immunity (CRISPR-Cas9, Jinek/Doudna/Charpentier Science 2012)"),
            ("10.1016/j.immuni.2005.06.008", "Suppression of RNA Recognition by Toll-like Receptors: Impact of Nucleoside Modification (Karikó & Weissman mRNA 2005)"),
            ("10.1038/s41586-021-03819-2", "Highly Accurate Protein Structure Prediction with AlphaFold (Jumper et al. Nature 2021)"),
            ("10.1038/s41586-024-07487-w", "Accurate Structure Prediction of Biomolecular Interactions with AlphaFold 3 (Abramson et al. Nature 2024)"),
            ("10.1126/science.ade2574", "Evolutionary-Scale Prediction of Atomic-Level Protein Structure with a Language Model (ESMFold, Lin et al. Science 2023)"),
            ("10.1016/j.cell.2015.05.002", "Highly Parallel Genome-Wide Expression Profiling of Individual Cells Using Nanoliter Droplets (Drop-seq, Macosko et al. Cell 2015)"),
            ("10.1126/science.271.5256.1734", "Enhancement of Antitumor Immunity by CTLA-4 Blockade (James Allison Science 1996)"),
            ("10.1038/nn1525", "Millisecond-Timescale, Genetically Targeted Optical Control of Neural Activity (Optogenetics, Boyden/Deisseroth 2005)"),
            ("10.1038/nature07935", "Single Lgr5 Stem Cells Build Crypt-Villus Structures In Vitro (Organoids, Sato/Clevers Nature 2009)"),
            ("10.1126/science.aaf2403", "Visualization and Analysis of Gene Expression in Tissue Sections by Spatial Transcriptomics (Ståhl et al. Science 2016)"),
            ("10.1038/s41586-020-2829-0", "Atomic-Resolution Protein Structure Determination by Cryo-EM (Nakane et al. Nature 2020)"),
        ],
    ),
    (
        "World Models",
        [
            ("10.1145/122344.122377", "Dyna, an integrated architecture for learning, planning, and reacting (Sutton 1991)"),
            ("10.1038/nrn2787", "The free-energy principle: a unified brain theory? (Friston 2010)"),
            ("10.48550/arxiv.1809.01999", "Recurrent World Models Facilitate Policy Evolution (Ha & Schmidhuber 2018)"),
            ("10.48550/arxiv.1811.04551", "Learning Latent Dynamics for Planning from Pixels (PlaNet, Hafner et al. 2019)"),
            ("10.48550/arxiv.1912.01603", "Dream to Control: Learning Behaviors by Latent Imagination (Dreamer, Hafner et al. 2020)"),
            ("10.1038/s41586-020-03051-4", "Mastering Atari, Go, chess and shogi by planning with a learned model (MuZero, Schrittwieser et al. 2020)"),
            ("10.48550/arxiv.2010.02193", "Mastering Atari with Discrete World Models (DreamerV2, Hafner et al. 2021)"),
            ("10.1109/cvpr52729.2023.01499", "Self-Supervised Learning from Images with a Joint-Embedding Predictive Architecture (I-JEPA, Assran et al. 2023)"),
            ("10.1038/s41586-025-08744-2", "Mastering diverse control tasks through world models (DreamerV3, Hafner et al. 2025 Nature)"),
            ("10.48550/arxiv.2209.00588", "Transformers are Sample-Efficient World Models (IRIS, Micheli et al. 2023)"),
            ("10.48550/arxiv.2402.15391", "Genie: Generative Interactive Environments (Bruce et al. 2024)"),
            ("10.48550/arxiv.2404.08471", "Revisiting Feature Prediction for Learning Visual Representations from Video (V-JEPA, Bardes et al. 2024)"),
            ("10.48550/arxiv.2310.06114", "Learning Interactive Real-World Simulators (UniSim, Yang et al. 2024)"),
            ("10.48550/arxiv.2408.14837", "Diffusion Models Are Real-Time Game Engines (GameNGen, Valevski et al. 2024/2025)"),
            ("10.48550/arxiv.2501.03575", "Cosmos World Foundation Model Platform for Physical AI (NVIDIA Cosmos 2025)"),
            ("10.48550/arxiv.2309.17080", "GAIA-1: A Generative World Model for Autonomous Driving (Hu et al. 2023)"),
            ("10.48550/arxiv.2206.14176", "DayDreamer: World Models for Physical Robot Learning (Wu et al. 2022/2023)"),
            ("10.1109/tiv.2024.3398357", "World Models for Autonomous Driving: An Initial Survey (2024)"),
            ("10.48550/arxiv.1511.09249", "On Learning to Think: Algorithmic Information Theory for Novel Combinations (Schmidhuber 2015)"),
            ("10.48550/arxiv.1802.03006", "Learning and Querying Fast Generative Models for Reinforcement Learning (Buesing et al. 2018)"),
            ("10.48550/arxiv.2411.04983", "DINO-WM: World Models on Pre-trained Visual Features enable Zero-shot Planning (Zhou et al. 2024/2025)"),
            ("10.48550/arxiv.2405.12399", "DIAMOND: Diffusion for World Modeling — Visual Details Matter in Atari (Alonso et al. 2024)"),
            ("10.48550/arxiv.2310.16828", "TD-MPC2: Scalable, Robust World Models for Continuous Control (Hansen et al. 2024)"),
            ("10.48550/arxiv.2309.09777", "DriveDreamer: Towards Real-world-driven World Models for Autonomous Driving (Wang et al. 2023)"),
            ("10.48550/arxiv.2311.16038", "OccWorld: Learning a 3D Occupancy World Model for Autonomous Driving (Zheng et al. 2024)"),
            ("10.48550/arxiv.2310.09615", "STORM: Efficient Stochastic Transformer based World Models for RL (Zhang et al. 2023)"),
            ("10.48550/arxiv.2405.15223", "iVideoGPT: Interactive VideoGPTs are Scalable World Models (Wu et al. 2024)"),
            ("10.48550/arxiv.2401.09985", "WorldDreamer: Towards General World Models for Video Generation (Wang et al. 2024)"),
            ("10.48550/arxiv.2405.17398", "Vista: A Generalizable Driving World Model with High Fidelity and Versatile Controllability (Gao et al. 2024)"),
            ("10.48550/arxiv.2406.09455", "Pandora: Towards General World Model with Natural Language Actions and Video States (Xiang et al. 2024)"),
            ("10.1109/iccv51701.2025.00799", "AETHER: Geometric-Aware Unified World Modeling (ICCV 2025)"),
        ],
    ),
    (
        "Cybersecurity",
        [
            ("10.1109/tdsc.2006.50", "Detecting Phishing Web Pages with Visual Similarity Assessment Based on Earth Mover's Distance (EMD, Fu, Liu, Deng, IEEE TDSC 2006)"),
            ("10.1109/tnn.2011.2161999", "Textual and Visual Content-Based Anti-Phishing: A Bayesian Approach (Zhang, Liu, Chow, Liu, IEEE TNN 2011)"),
            ("10.1109/mic.2006.23", "An Antiphishing Strategy Based on Visual Similarity Assessment (Liu, Deng, Huang, Fu, IEEE IC 2006)"),
            ("10.1016/j.future.2009.07.012", "Discovering Phishing Target Based on Semantic Link Network (Liu et al., FGCS 2010)"),
            ("10.1109/mic.2011.103", "Antiphishing through Phishing Target Discovery (Liu et al., IEEE IC 2012)"),
            ("10.1145/2078827.2078838", "Smartening the Crowds: Computational Techniques for Improving Human Verification to Fight Phishing Scams (Liu, Xiang, Pendleton, Hong, Liu, SOUPS 2011)"),
            ("10.1145/1143120.1143132", "The Methodology and an Application to Fight against Unicode Attacks (Fu, Deng, Liu, Little, SOUPS 2006)"),
            ("10.1080/15567280600995501", "REGAP: A Tool for Unicode-Based Web Identity Fraud Detection (Fu, Deng, Liu, JDFP 2006)"),
            ("10.1109/tpds.2014.2346504", "On Mitigating the Risk of Cross-VM Covert Channels in a Public Cloud (Zhang, Su, Wang, Wang, Liu, Lau, IEEE TPDS 2014)"),
            ("10.1145/359340.359342", "RSA Public-Key Cryptosystem (Rivest, Shamir, Adleman 1978)"),
            ("10.1145/359168.359176", "How to Share a Secret (Shamir Secret Sharing 1979)"),
            ("10.1109/TSE.1987.232894", "An Intrusion-Detection Model (Dorothy Denning 1987)"),
            ("10.1007/11681878_14", "Calibrating Noise to Sensitivity in Private Data Analysis (Differential Privacy, Dwork et al. 2006)"),
            ("10.1109/SP.2019.00002", "Spectre Attacks: Exploiting Speculative Execution (Kocher et al. 2019)"),
            ("10.1137/0218012", "The Knowledge Complexity of Interactive Proof Systems (Zero-Knowledge Proofs, Goldwasser-Micali-Rackoff 1989)"),
            ("10.1109/SP.2015.44", "SoK: Research Perspectives and Challenges for Bitcoin and Cryptocurrencies"),
            ("10.1145/359657.359659", "Using Encryption for Authentication in Large Networks of Computers (Needham-Schroeder 1978)"),
            ("10.1109/SP.2017.49", "Towards Evaluating the Robustness of Neural Networks (Carlini & Wagner 2017)"),
            ("10.1145/1315245.1315318", "The Geometry of Innocent Flesh on the Bone: Return-Into-libc / ROP (Shacham 2007)"),
            ("10.1145/2976749.2978318", "Deep Learning with Differential Privacy (Abadi et al. 2016)"),
            ("10.1109/SP.2010.30", "All You Ever Wanted to Know About Dynamic Taint Analysis and Forward Symbolic Execution (Schwartz et al. 2010)"),
            ("10.1145/1315245.1315313", "Dynamic Taint Analysis / Security Foundations"),
            ("10.1109/SP.2013.13", "SoK: Eternal War in Memory (Szekeres et al. 2013)"),
            ("10.1109/SP.2016.17", "SoK: (State of) The Art of War: Offensive Techniques in Binary Analysis (Shoshitaishvili / angr 2016)"),
            ("10.1109/SP.2012.34", "Fuzzing / Vulnerability Discovery Foundations"),
            ("10.1145/2976749.2978428", "Coverage-based Greybox Fuzzing as Markov Chain (AFLFast, Böhme et al. 2016)"),
            ("10.1109/SP.2018.00044", "Meltdown: Reading Kernel Memory from User Space (Lipp et al. 2018)"),
            ("10.1145/2810103.2813677", "Model Inversion Attacks that Exploit Confidence Information (Fredrikson et al. 2015)"),
            ("10.1109/SP.2017.41", "Membership Inference Attacks Against Machine Learning Models (Shokri et al. 2017)"),
            ("10.1145/3133956.3134077", "DeepLog: Anomaly Detection and Diagnosis from System Logs through Deep Learning (Du et al. 2017)"),
            ("10.1145/3485447.3512217", "ET-BERT: A Contextualized Datagram Representation for Encrypted Traffic Classification (Lin et al. 2022)"),
            ("10.1145/1653662.1653687", "Hey, You, Get Off of My Cloud (Ristenpart et al. 2009)"),
            ("10.1109/SP.2016.41", "SoK: Using Visualization to Enhance Network Security / Malicious Traffic"),
            ("10.1145/2382196.2382222", "Tor / Anonymity & Privacy Network Analysis"),
            ("10.1145/3243734.3243834", "BGP / RPKI Security & Routing Measurement"),
            ("10.1109/EuroSP.2016.36", "AppScanner: Automatic Fingerprinting of Smartphone Apps from Encrypted Traffic (Taylor et al. 2016)"),
            ("10.1145/3372297.3417250", "Deep Learning Intrusion Detection / Open-World Security"),
            ("10.1145/2663716.2663755", "The Matter of Heartbleed (Durumeric et al. 2014)"),
            ("10.1109/ISCA.2014.6853210", "Flipping Bits in Memory Without Accessing Them: Rowhammer (Kim et al. 2014)"),
            ("10.1145/1315245.1315262", "SoK / Return-Oriented Programming & Exploit Mitigation"),
            ("10.1109/SP.2019.00055", "SoK: Security and Privacy in Smart Home / IoT & Mirai"),
            ("10.1145/3133956.3134057", "Understanding the Mirai Botnet / IoT Security"),
            ("10.1109/SP.2019.00018", "Backstabber's Knife Collection / Open-Source Software Supply Chain Security"),
            ("10.1109/SP.2018.00020", "Formal Verification of TLS 1.3 (Bhargavan et al. / Cremers et al.)"),
            ("10.1145/2810103.2813604", "Logjam / Imperfect Forward Secrecy: Diffie-Hellman Fails in Practice (Adrian et al. 2015)"),
        ],
    ),
    (
        "Computing & AI",
        [
            ("10.1109/CVPR.2016.90", "ResNet (already seeded — expands forward/backward frontier)"),
            ("10.18653/v1/N19-1423", "BERT (from Round 10 — expands forward/backward frontier)"),
            ("10.1038/nature14539", "Deep Learning (LeCun/Bengio/Hinton 2015)"),
            ("10.1145/3065386", "AlexNet (Krizhevsky/Sutskever/Hinton)"),
            ("10.1038/nature14236", "DQN Deep Reinforcement Learning (Mnih et al. 2015)"),
            ("10.1038/nature16961", "AlphaGo (Silver et al. 2016)"),
            ("10.1109/CVPR.2017.243", "Densely Connected Convolutional Networks (DenseNet)"),
            ("10.1109/CVPR.2016.91", "You Only Look Once: Unified, Real-Time Object Detection (YOLO)"),
            ("10.1145/3422622", "Generative Adversarial Networks (Goodfellow et al.)"),
            ("10.1109/ICCV.2017.322", "Mask R-CNN (He et al. 2017)"),
            ("10.1162/neco.1997.9.8.1735", "Long Short-Term Memory (LSTM, Hochreiter & Schmidhuber 1997)"),
            ("10.1007/BF00994018", "Support-Vector Networks (Cortes & Vapnik 1995)"),
        ],
    ),
]


def domain_slug(domain):
    return domain.lower().replace(" & ", "_").replace(" ", "_")


OPENALEX_LIST_EXHAUSTED = False


def openalex_get(url):
    global OPENALEX_LIST_EXHAUSTED
    if OPENALEX_LIST_EXHAUSTED and "filter=" in url:
        raise RuntimeError("OpenAlex daily list budget exhausted (fast failover to Semantic Scholar)")
    sep = "&" if "?" in url else "?"
    if "mailto=" not in url:
        url = f"{url}{sep}mailto=liuwy@zgclab.edu.cn"
    time.sleep(0.35)
    for attempt in range(3):
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=18) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = ""
            try:
                body = e.read().decode("utf-8", "ignore")
            except Exception:
                pass
            if e.code == 429 and "Insufficient budget" in body:
                if "filter=" in url:
                    OPENALEX_LIST_EXHAUSTED = True
                raise RuntimeError("OpenAlex 429 daily budget exhausted") from e
            if e.code in (429, 500, 502, 503, 504) and attempt < 2:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise


def _s2_paper_to_work(p):
    if not p or not p.get("title"):
        return None
    ext = p.get("externalIds") or {}
    doi = ext.get("DOI")
    pid = (p.get("paperId") or hashlib.sha1(p["title"].encode("utf-8")).hexdigest())[:16]
    authors = [{"author": {"display_name": a.get("name")}} for a in (p.get("authors") or [])[:4] if a.get("name")]
    return {
        "id": f"https://semanticscholar.org/S2_{pid}",
        "doi": f"https://doi.org/{doi}" if doi else None,
        "title": p.get("title"),
        "publication_year": p.get("year"),
        "cited_by_count": p.get("citationCount") or 0,
        "authorships": authors,
        "referenced_works": [],
        "primary_topic": {},
        "topics": [],
    }


def fetch_s2_neighborhood(doi):
    """Official Semantic Scholar Graph API fallback returning (ancestors, descendants) in one polite GET."""
    if not doi:
        return [], []
    clean_doi = doi.replace("https://doi.org/", "").strip()
    q = urllib.parse.quote(clean_doi, safe="")
    fields = (
        "paperId,title,year,citationCount,authors,"
        "references.paperId,references.title,references.year,references.citationCount,references.authors,references.externalIds,"
        "citations.paperId,citations.title,citations.year,citations.citationCount,citations.authors,citations.externalIds"
    )
    url = f"https://api.semanticscholar.org/graph/v1/paper/DOI:{q}?fields={fields}"
    time.sleep(1.1)
    for attempt in range(3):
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=22) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            ancs = [w for w in (_s2_paper_to_work(x) for x in (data.get("references") or [])) if w]
            descs = [w for w in (_s2_paper_to_work(x) for x in (data.get("citations") or [])) if w]
            return ancs, descs
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2:
                time.sleep(3.0 * (attempt + 1))
                continue
            print(f"  [WARN] S2 neighborhood fetch failed ({clean_doi}): HTTP {e.code}")
            return [], []
        except Exception as e:
            print(f"  [WARN] S2 neighborhood fetch failed ({clean_doi}): {e}")
            return [], []
    return [], []


SELECT_FIELDS = "id,doi,title,publication_year,cited_by_count,authorships,referenced_works,primary_topic,topics"

CYBER_KEYWORDS = (
    "security", "cyber", "cryptograph", "encryption", "cipher", "rsa", "aes", "tls", "ssl",
    "privacy", "differential privacy", "anonymity", "tor ", "intrusion", "malware", "botnet",
    "ransomware", "phishing", "phish", "antiphishing", "anti-phishing", "unicode attack", "identity fraud",
    "covert channel", "cross-vm", "vulnerabilit", "exploit", "fuzzing", "fuzz", "taint analysis",
    "symbolic execution", "binary analysis", "memory corruption", "buffer overflow", "rop",
    "return-oriented", "spectre", "meltdown", "rowhammer", "side-channel", "side channel",
    "timing attack", "cache attack", "power analysis", "zero-knowledge", "zero knowledge",
    "secret sharing", "authentication", "access control", "blockchain", "bitcoin", "smart contract",
    "adversarial example", "adversarial attack", "adversarial robustness", "membership inference",
    "model inversion", "backdoor", "trojan", "poisoning", "watermark", "steganograph", "forensic",
    "encrypted traffic", "anomaly detection", "log anomaly", "bgp", "rpki", "dnssec", "heartbleed",
    "diffie-hellman", "forward secrecy", "supply chain", "sandbox", "enclave", "sgx", "trustzone",
)

WORLD_MODEL_KEYWORDS = (
    "world model", "world models", "world simulator", "world simulation", "world foundation model",
    "latent dynamics", "latent imagination", "joint-embedding predictive", "i-jepa", "v-jepa", "jepa",
    "dreamer", "daydreamer", "planet:", "muzero", "genie:", "unisim", "gamengen", "gaia-1",
    "cosmos world", "model-based reinforcement learning", "model-based rl", "model-based control",
    "model-based planning", "free-energy principle", "active inference", "predictive processing",
    "predictive coding", "mental model", "interactive environment", "video prediction",
    "future frame prediction", "embodied simulator", "physical ai", "counterfactual rollout",
    "dyna,", "dyna-", "sim2real", "differentiable physics", "neural physics", "intuitive physics",
)

AI_KEYWORDS = (
    "neural network", "deep learning", "machine learning", "reinforcement learning", "language model",
    "llm", "transformer", "attention", "bert", "gpt", "deepseek", "chain-of-thought", "prompting",
    "diffusion", "generative adversarial", "gan ", "convolutional", "cnn", "resnet", "mobilenet",
    "yolo", "object detection", "image classification", "image-to-image", "computer vision",
    "natural language processing", "speech recognition", "distilling the knowledge", "knowledge distillation",
    "autoencoder", "word2vec", "lstm", "recurrent neural", "feedforward network", "imagenet",
    "support-vector", "gradient boosting", "representation learning", "foundation model",
)


def classify_domain(work, fallback_domain):
    """Classify a paper's true domain using OpenAlex primary_topic/topics + title keywords (zero extra API calls)."""
    title = (work.get("title") or "").lower()
    pt = work.get("primary_topic") or {}
    pt_name = (pt.get("display_name") or "").lower()
    sf_name = ((pt.get("subfield") or {}).get("display_name") or "").lower()
    fd_name = ((pt.get("field") or {}).get("display_name") or "").lower()
    dm_name = ((pt.get("domain") or {}).get("display_name") or "").lower()
    topic_names = " ".join((t.get("display_name") or "").lower() for t in (work.get("topics") or [])[:4])

    blob = f"{title} | {pt_name} | {sf_name} | {topic_names}"

    # 1. Explicit World Models signal (checked before generic AI so World Models stays distinct)
    if any(k in title for k in WORLD_MODEL_KEYWORDS):
        return "World Models"

    # 2. Explicit Cybersecurity signal (in title or primary topic/subfield)
    if any(k in title for k in CYBER_KEYWORDS):
        return "Cybersecurity"
    if any(k in pt_name or k in sf_name for k in ("security", "cryptograph", "privacy", "forensic", "malware", "intrusion", "blockchain")):
        return "Cybersecurity"

    # 3. Computing & AI signal (pure AI/ML/CV/NLP/LLM without security/world-model keywords)
    if any(k in title for k in AI_KEYWORDS):
        return "Computing & AI"
    if any(k in sf_name or k in pt_name for k in ("artificial intelligence", "computer vision", "machine learning", "natural language", "pattern recognition", "neural network")):
        return "Computing & AI"

    # 3. Other major domains from OpenAlex primary_topic
    if any(k in sf_name or k in pt_name for k in ("hardware", "architecture", "vlsi", "semiconductor", "microprocessor")):
        return "Hardware"
    if any(k in sf_name or k in pt_name for k in ("computer networks", "operating system", "distributed", "software", "database", "information systems")):
        return "Systems & Standards"
    if "mathematics" in fd_name or "statistics" in sf_name or "game theory" in blob:
        return "Math & GameTheory"
    if "physics" in fd_name or "astronomy" in fd_name:
        return "Physics"
    if "medicine" in fd_name or "biolog" in fd_name or "neuroscience" in fd_name or "psycholog" in fd_name or "health" in dm_name or "life sciences" in dm_name:
        return "Biology & Med"
    if "social sciences" in dm_name or "arts" in dm_name or "humanities" in fd_name or "education" in fd_name or "linguist" in sf_name:
        return "Biology & Med"
    if "computer science" in fd_name:
        return "Computing & AI"

    return fallback_domain


def fetch_by_doi(doi):
    q = urllib.parse.quote(f"https://doi.org/{doi}", safe="")
    url = f"https://api.openalex.org/works/{q}?select={SELECT_FIELDS}"
    try:
        return openalex_get(url)
    except Exception as e:
        print(f"  [WARN] DOI fetch failed ({doi}): {e}")
        return None


def fetch_single_oa(oa_id_or_doi_url):
    """Fetch a single work by OpenAlex ID or DOI URL (does NOT consume OpenAlex list/filter daily budget!)."""
    if oa_id_or_doi_url.startswith("https://doi.org/"):
        key = urllib.parse.quote(oa_id_or_doi_url, safe="")
    else:
        key = oa_id_or_doi_url.split("/")[-1]
    url = f"https://api.openalex.org/works/{key}?select={SELECT_FIELDS}&mailto=liuwy@zgclab.edu.cn"
    time.sleep(0.18)
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=14) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def fetch_opencitations_forward_oa(doi, top_k=6, sample_cap=14):
    """Fetch citing DOIs from OpenCitations COCI v2 (free, no key) and resolve via OpenAlex single-work endpoint."""
    if not doi:
        return []
    clean_doi = doi.replace("https://doi.org/", "").strip()
    url = f"https://api.opencitations.net/index/api/v2/citations/doi:{urllib.parse.quote(clean_doi, safe='/')}"
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=16) as resp:
            rows = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        print(f"  [WARN] OpenCitations fetch failed ({clean_doi}): {e}")
        return []
    citing_dois = []
    seen = set()
    for r in rows:
        c = r.get("citing") or ""
        for tok in c.split():
            if tok.startswith("doi:"):
                d = tok[4:].strip().lower()
                if d and d not in seen:
                    seen.add(d)
                    citing_dois.append(d)
                break
    if not citing_dois:
        return []
    # Spread sample across the citation list (early landmarks + mid + recent) to catch high-impact descendants
    if len(citing_dois) > sample_cap:
        step = max(1, len(citing_dois) // sample_cap)
        picked = citing_dois[::step][:sample_cap]
    else:
        picked = citing_dois
    works = []
    for d in picked:
        w = fetch_single_oa(f"https://doi.org/{d}")
        if w and w.get("title"):
            works.append(w)
    works.sort(key=lambda x: x.get("cited_by_count") or 0, reverse=True)
    return works[: max(top_k + 2, 8)]


def fetch_batch(oa_ids):
    if not oa_ids:
        return []
    short = [x.split("/")[-1] for x in oa_ids[:40]]
    url = f"https://api.openalex.org/works?filter=openalex:{'|'.join(short)}&per-page=40&select={SELECT_FIELDS}"
    try:
        return openalex_get(url).get("results", [])
    except Exception as e:
        print(f"  [INFO] OpenAlex batch fallback -> single-work fetch ({e})")
        res = []
        for wid in short[:12]:
            w = fetch_single_oa(wid)
            if w and w.get("title"):
                res.append(w)
        return res


def fetch_forward_citing(oa_id, top_k=6, doi=None):
    """Fetch highest-cited papers that CITE oa_id (OpenAlex primary -> OpenCitations+OA-single failover)."""
    short = oa_id.split("/")[-1]
    url = f"https://api.openalex.org/works?filter=cites:{short}&sort=cited_by_count:desc&per-page={max(10, top_k + 4)}&select={SELECT_FIELDS}"
    try:
        return openalex_get(url).get("results", [])
    except Exception as e:
        print(f"  [INFO] OpenAlex forward fallback -> OpenCitations+OA-single ({short}: {e})")
        if doi:
            return fetch_opencitations_forward_oa(doi, top_k=top_k)
        return []


def fmt_authors(authorships):
    names = []
    for a in (authorships or [])[:3]:
        au = a.get("author") or {}
        if au.get("display_name"):
            names.append(au["display_name"])
    if not names:
        return "Unknown"
    return "; ".join(names) + (" et al." if len(authorships or []) > 3 else "")


def load_existing():
    nodes, edges, oa_to_id, doi_to_id = {}, {}, {}, {}
    for fn in sorted(os.listdir(SHARDS_DIR)):
        fp = os.path.join(SHARDS_DIR, fn)
        if fn.startswith("nodes_") and fn.endswith(".jsonl"):
            with open(fp, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    n = json.loads(line)
                    nodes[n["id"]] = n
                    if n.get("openalex_id"):
                        oa_to_id[n["openalex_id"]] = n["id"]
                    if n.get("doi"):
                        doi_to_id[n["doi"].lower()] = n["id"]
        elif fn == "edges_all.jsonl":
            with open(fp, "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    e = json.loads(line)
                    edges[(e["source"], e["target"])] = e
    # Apply Append-Only metadata_patch domain reclassifications in memory so frontier selection never drifts
    amend_dir = os.path.join(ATLAS_DIR, "amendments")
    if os.path.isdir(amend_dir):
        for fn in sorted(os.listdir(amend_dir)):
            if not fn.endswith(".jsonl"):
                continue
            with open(os.path.join(amend_dir, fn), "r", encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    am = json.loads(line)
                    if am.get("action") == "metadata_patch" and am.get("target_type") == "node" and am.get("new_domain"):
                        tid = am.get("target_id")
                        if tid in nodes:
                            nodes[tid]["domain"] = am["new_domain"]
    return nodes, edges, oa_to_id, doi_to_id


def next_round_info(domain_override=None):
    prev = []
    if os.path.exists(HISTORY_PATH):
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            for ln in f:
                if ln.strip():
                    prev.append(json.loads(ln))
    round_num = (prev[-1]["round"] + 1) if prev else 4
    # Count only focused bidirectional rounds (round >= 12) so Round 12 starts with Cybersecurity, Round 13 AI, etc.
    focused_prev = [p for p in prev if p.get("round", 0) >= 12]
    rot_idx = len(focused_prev) % len(DOMAIN_ROTATION)
    if domain_override:
        for d, seeds in DOMAIN_ROTATION:
            if d.lower() == domain_override.lower():
                return round_num, d, seeds
    d, seeds = DOMAIN_ROTATION[rot_idx]
    return round_num, d, seeds


def append_jsonl(path, objs):
    if not objs:
        return
    with open(path, "a", encoding="utf-8") as f:
        for o in objs:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")


def rebuild_index(nodes, edges, history_rows):
    node_list = sorted(nodes.values(), key=lambda x: (x.get("year") or 9999, x["id"]))
    edge_list = list(edges.values())
    shard_manifest = {}
    for fn in sorted(os.listdir(SHARDS_DIR)):
        if not fn.endswith(".jsonl"):
            continue
        fp = os.path.join(SHARDS_DIR, fn)
        with open(fp, "r", encoding="utf-8") as f:
            cnt = sum(1 for ln in f if ln.strip())
        shard_manifest[f"shards/{fn}"] = {
            "count": cnt,
            "bytes": os.path.getsize(fp),
            "sha256": hashlib.sha256(open(fp, "rb").read()).hexdigest()[:16],
        }
    stats = {
        "totalNodes": len(node_list),
        "totalEdges": len(edge_list),
        "curatedPillars": sum(1 for n in node_list if n["evidence_tier"] == "curated_pillar"),
        "autoCrawledNodes": sum(1 for n in node_list if n["evidence_tier"] == "E0_auto_citation_crawl"),
        "swarmNodes": sum(1 for n in node_list if n["evidence_tier"] == "E0_swarm_worker"),
        "completedRounds": history_rows[-1]["round"] if history_rows else 3,
        "lastUpdatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }
    full_obj = {
        "schema": "triza.ingenuity.atlas.v0.3",
        "dataLicense": "CC BY-SA 4.0",
        "licenseUrl": "https://creativecommons.org/licenses/by-sa/4.0/",
        "generatedAt": stats["lastUpdatedAt"],
        "appendOnlyPolicy": "Immutable history: amendments and E0->E1-t upgrades append new records without deleting prior commits.",
        "stats": stats,
        "nodes": node_list,
        "edges": edge_list,
    }
    with open(os.path.join(ATLAS_DIR, "human_thought_atlas.json"), "w", encoding="utf-8") as f:
        json.dump(full_obj, f, ensure_ascii=False, indent=2)
    with open(os.path.join(ATLAS_DIR, "index.json"), "w", encoding="utf-8") as f:
        json.dump({"schema": "triza.ingenuity.index.v0.3", "dataLicense": "CC BY-SA 4.0", "stats": stats, "shards": shard_manifest}, f, ensure_ascii=False, indent=2)


def make_auto_node(w, domain, round_num, role_tag):
    oa_id = w["id"]
    if "semanticscholar.org/S2_" in oa_id:
        nid = f"S2_{oa_id.split('S2_')[-1]}"
    else:
        nid = f"OA_{oa_id.split('/')[-1]}"
    return {
        "id": nid,
        "title": (w.get("title") or "Untitled")[:140],
        "authors": fmt_authors(w.get("authorships")),
        "year": w.get("publication_year"),
        "domain": domain,
        "tier": f"L{round_num}_{role_tag}",
        "doi": (w.get("doi") or "").replace("https://doi.org/", "") or None,
        "openalex_id": oa_id,
        "cited_by_count": w.get("cited_by_count"),
        "ref_count": len(w.get("referenced_works") or []),
        "expandable": True,
        "evidence_tier": "E0_auto_citation_crawl",
        "crawler_round": round_num,
        "summary": f"Round-{round_num} {role_tag} ({domain}; cited_by={w.get('cited_by_count', 0):,}); awaiting volunteer Byline E1-t audit.",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain", default=None, help="Optional domain override (Cybersecurity or Computing & AI)")
    ap.add_argument("--seeds-per-round", type=int, default=2, help="Number of highest-cited seeds to expand bidirectionally per round")
    ap.add_argument("--top-k", type=int, default=6, help="Top-K (5-10) highest-cited nodes per direction (backward & forward)")
    args = ap.parse_args()

    nodes, edges, oa_to_id, doi_to_id = load_existing()
    round_num, domain, domain_seeds = next_round_info(args.domain)
    print(f"=== Bidirectional Crawl Round {round_num} | Domain: {domain} (Top-{args.top_k} Backward + Top-{args.top_k} Forward) ===")

    new_nodes_by_domain = defaultdict(list)
    new_edges = []
    frontier = []  # (node_id, oa_work_dict)

    # 1. Inject up to 2 not-yet-present landmark seeds for this domain
    for doi, _desc in domain_seeds:
        if len(frontier) >= args.seeds_per_round:
            break
        if doi.lower() in doi_to_id:
            continue
        w = fetch_by_doi(doi)
        if not w or not w.get("title"):
            continue
        oa_id = w["id"]
        if oa_id in oa_to_id:
            continue
        n_obj = make_auto_node(w, domain, round_num, "HighImpactSeed")
        nid = n_obj["id"]
        nodes[nid] = n_obj
        oa_to_id[oa_id] = nid
        doi_to_id[doi.lower()] = nid
        new_nodes_by_domain[domain].append(n_obj)
        frontier.append((nid, w))
        print(f"  + Seed {nid}: {n_obj['title'][:65]} ({n_obj['year']}, cited={n_obj['cited_by_count']:,})")
        time.sleep(0.15)

    # 2. Fill remaining frontier slots with highest-cited existing nodes in this domain lacking either backward or forward links
    out_counts = defaultdict(int)
    in_counts = defaultdict(int)
    for (s, t) in edges:
        out_counts[s] += 1
        in_counts[t] += 1

    need = max(0, args.seeds_per_round - len(frontier))
    if need > 0:
        cands = [
            n for n in nodes.values()
            if n.get("domain") == domain
            and n.get("openalex_id")
            and (out_counts[n["id"]] < 2 or (in_counts[n["id"]] < 2 and (n.get("ref_count") or 0) >= 2))
            and n["id"] not in {fw[0] for fw in frontier}
        ]
        cands.sort(key=lambda x: x.get("cited_by_count") or 0, reverse=True)
        if cands:
            for w in fetch_batch([c["openalex_id"] for c in cands[:need]]):
                nid = oa_to_id.get(w["id"])
                if nid:
                    frontier.append((nid, w))
                    print(f"  * Frontier {nid}: {nodes[nid]['title'][:65]} ({nodes[nid].get('year')}, cited={nodes[nid].get('cited_by_count') or 0:,})")

    # 3. Bidirectional expansion: Top-K Backward (ancestors) + Top-K Forward (descendants)
    for center_nid, center_work in frontier:
        cy = center_work.get("publication_year") or 2020
        center_doi = (center_work.get("doi") or "").replace("https://doi.org/", "") or nodes[center_nid].get("doi")

        # 3a. BACKWARD (referenced_works -> highest-cited ancestors)
        ref_ids = center_work.get("referenced_works") or []
        anc_cands = fetch_batch(ref_ids[:40]) if ref_ids else []
        fwd_cands = fetch_forward_citing(center_work["id"], top_k=args.top_k, doi=center_doi)

        # Automatic dual-engine failover to Semantic Scholar when OpenAlex list budget is exhausted
        if (not anc_cands and not fwd_cands) and center_doi:
            s2_anc, s2_fwd = fetch_s2_neighborhood(center_doi)
            if not anc_cands:
                anc_cands = s2_anc
            if not fwd_cands:
                fwd_cands = s2_fwd

        if anc_cands:
            valid_anc = [
                a for a in anc_cands
                if a.get("title") and isinstance(a.get("publication_year"), int) and a["publication_year"] <= cy
            ]
            valid_anc.sort(key=lambda x: x.get("cited_by_count") or 0, reverse=True)
            for anc in valid_anc[: args.top_k]:
                oa_id = anc["id"]
                anc_doi = (anc.get("doi") or "").replace("https://doi.org/", "").lower()
                if oa_id in oa_to_id:
                    anc_nid = oa_to_id[oa_id]
                elif anc_doi and anc_doi in doi_to_id:
                    anc_nid = doi_to_id[anc_doi]
                else:
                    true_dom = classify_domain(anc, domain)
                    n_obj = make_auto_node(anc, true_dom, round_num, "TopAncestor")
                    anc_nid = n_obj["id"]
                    nodes[anc_nid] = n_obj
                    oa_to_id[oa_id] = anc_nid
                    if n_obj["doi"]:
                        doi_to_id[n_obj["doi"].lower()] = anc_nid
                    new_nodes_by_domain[true_dom].append(n_obj)
                if anc_nid != center_nid and (anc_nid, center_nid) not in edges:
                    e_obj = {
                        "source": anc_nid,
                        "target": center_nid,
                        "relation": "cited_ancestor_candidate",
                        "evidence_tier": "E0_auto_citation_crawl",
                        "crawler_round": round_num,
                    }
                    edges[(anc_nid, center_nid)] = e_obj
                    new_edges.append(e_obj)

        # 3b. FORWARD (cites:center -> highest-cited descendants)
        if fwd_cands:
            valid_fwd = [
                f for f in fwd_cands
                if f.get("title") and isinstance(f.get("publication_year"), int) and f["publication_year"] >= cy
            ]
            valid_fwd.sort(key=lambda x: x.get("cited_by_count") or 0, reverse=True)
            for desc in valid_fwd[: args.top_k]:
                oa_id = desc["id"]
                desc_doi = (desc.get("doi") or "").replace("https://doi.org/", "").lower()
                if oa_id in oa_to_id:
                    desc_nid = oa_to_id[oa_id]
                elif desc_doi and desc_doi in doi_to_id:
                    desc_nid = doi_to_id[desc_doi]
                else:
                    true_dom = classify_domain(desc, domain)
                    n_obj = make_auto_node(desc, true_dom, round_num, "TopDescendant")
                    desc_nid = n_obj["id"]
                    nodes[desc_nid] = n_obj
                    oa_to_id[oa_id] = desc_nid
                    if n_obj["doi"]:
                        doi_to_id[n_obj["doi"].lower()] = desc_nid
                    new_nodes_by_domain[true_dom].append(n_obj)
                if center_nid != desc_nid and (center_nid, desc_nid) not in edges:
                    e_obj = {
                        "source": center_nid,
                        "target": desc_nid,
                        "relation": "cited_by_descendant_candidate",
                        "evidence_tier": "E0_auto_citation_crawl",
                        "crawler_round": round_num,
                    }
                    edges[(center_nid, desc_nid)] = e_obj
                    new_edges.append(e_obj)

    # 4. Append strictly to shard JSONL files (Append-Only!)
    total_new_nodes = 0
    for dom, nlist in new_nodes_by_domain.items():
        append_jsonl(os.path.join(SHARDS_DIR, f"nodes_{domain_slug(dom)}.jsonl"), nlist)
        total_new_nodes += len(nlist)
    append_jsonl(os.path.join(SHARDS_DIR, "edges_all.jsonl"), new_edges)

    round_rec = {
        "round": round_num,
        "domain": domain,
        "mode": f"bidirectional_top{args.top_k}",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "frontier_expanded": len(frontier),
        "new_nodes": total_new_nodes,
        "new_edges": len(new_edges),
        "total_nodes": len(nodes),
        "total_edges": len(edges),
    }
    append_jsonl(HISTORY_PATH, [round_rec])

    hist_rows = []
    with open(HISTORY_PATH, "r", encoding="utf-8") as f:
        for ln in f:
            if ln.strip():
                hist_rows.append(json.loads(ln))
    rebuild_index(nodes, edges, hist_rows)

    # 5. Re-render interactive drillable Explorer
    subprocess.run([sys.executable, RENDER_SCRIPT, "--split"], check=True)
    print(f"Round {round_num} ({domain} bidirectional) COMPLETE: +{total_new_nodes} nodes, +{len(new_edges)} edges -> Total: {len(nodes)} nodes, {len(edges)} edges")

    # 6. Run verify_pr.py gate
    v = subprocess.run([sys.executable, VERIFY_SCRIPT, "--atlas-dir", ATLAS_DIR], capture_output=True, text=True)
    print(v.stdout.strip())
    if v.returncode != 0:
        print(v.stderr.strip())
        sys.exit(v.returncode)


if __name__ == "__main__":
    main()
