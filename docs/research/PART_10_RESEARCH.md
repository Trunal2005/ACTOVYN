# Part 10 research and dependency verification

Sparse character and word TF-IDF features support a small supervised classifier on CPU. Character features generally tolerate spelling variants and capture Indic text fragments. The grouped held-out split measures transfer between the authored families. Temperature scaling improves comparability of diagnostic scores and helps select an abstention threshold. The pipeline fits all learned features on training text only and calibrates separately. [Scikit-learn installation](https://scikit-learn.org/stable/install.html) · [TF-IDF](https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html) · [Linear models](https://scikit-learn.org/stable/modules/linear_model.html) · [Grouped validation](https://scikit-learn.org/stable/modules/cross_validation.html) · [Data leakage](https://scikit-learn.org/stable/common_pitfalls.html) · [Calibration](https://scikit-learn.org/stable/modules/calibration.html)

The study distinguishes unrelated conversation, ambiguity, and unsupported effects. The embedding comparison calls only the existing pinned loopback provider and fits a small supervised classifier on its existing vectors. Persistence uses checked JSON numerical weights with no pickle, joblib deserialization, or executable data. [Out-of-scope intent research](https://aclanthology.org/D19-1131/) · [Ollama embedding API](https://docs.ollama.com/api/embed) · [Model persistence guidance](https://scikit-learn.org/stable/model_persistence.html)

| Local training dependency | Version | Upstream license and bundled notices | Verified wheel bytes |
| --- | --- | --- | ---: |
| [scikit-learn](https://pypi.org/project/scikit-learn/1.7.2/) | 1.7.2 | BSD-3-Clause | 8,702,057 |
| [NumPy](https://pypi.org/project/numpy/2.3.5/) | 2.3.5 | BSD-3-Clause with bundled notices | 12,779,090 |
| [SciPy](https://pypi.org/project/scipy/1.16.3/) | 1.16.3 | BSD-3-Clause with bundled notices | 38,529,877 |
| [joblib](https://pypi.org/project/joblib/1.5.3/) | 1.5.3 | BSD-3-Clause | 309,071 |
| [threadpoolctl](https://pypi.org/project/threadpoolctl/3.6.0/) | 3.6.0 | BSD-3-Clause | 18,638 |

PyPI published metadata, exact wheel hashes and license files were checked before installation. CPython 3.13 Windows x64 or portable wheels totaled 60,338,733 bytes. All five were installed offline from those files and fit on the existing machine without a GPU. Intended local use and distribution under the accompanying notices cost ₹0. Installed wheels' bundled terms must accompany redistribution where required. No API account, service, paid tool, premium component, model download, or new hardware was needed. Existing document generators, fonts and PDF renderer were reused. Published metadata and hashes (local run evidence) · Installation log (local run evidence)
