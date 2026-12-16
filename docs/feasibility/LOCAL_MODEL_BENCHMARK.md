# Part 02 local model benchmark

Measured on the existing Windows workstation with a Core i7-12650H, 15.68 GiB usable RAM, and an RTX 3050 Laptop GPU with 4 GiB VRAM. The dedicated service was Ollama 0.40.22, bound to `127.0.0.1:11435`. Its startup log reported `Ollama cloud disabled: true`. The pre-existing listener on port 11434 was left running.

## Candidates and selection

| Model | Quantization | Installed bytes | License or terms | Outcome |
| --- | --- | ---: | --- | --- |
| `gemma3:1b` | Q4_K_M | 815,319,791 | Gemma Terms | Reused existing weights. Passed 4 of 8 initial rubric checks. |
| `qwen3:1.7b` | Q4_K_M | 1,359,293,444 | Apache 2.0 | Downloaded for this comparison. Passed 7 of 8 on the first comparison, and 8 of 8 in each final run after the missing-field extraction prompt was clarified. |

The selected default is `qwen3:1.7b`. Its installed digest is `8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7`. Gemma remains an eligible explicit selection with digest `8648f39daa8fbf5b18c7b4e6a8fb4990c692751d49917417b8842ca5758e7ffc`. No weights are redistributed. [Gemma Terms](https://gemma.ai/resources/terms/) · [Qwen3 model card](https://huggingface.co/Qwen/Qwen3-1.7B)

The initial CUDA runner loaded weights into VRAM but timed out warming up. The app requests CPU inference with six threads, one concurrent run, a 2,048-token context and up to 400 output tokens. This choice avoids relying on an unverified GPU inference path.

## Results

| Condition | Rubric | Median warm wall | Median warm first token | Median generation |
| --- | ---: | ---: | ---: | ---: |
| Gemma initial renderer-free comparison | 4/8 | 2.18 s | 0.92 s | 33.14 tokens/s |
| Qwen final renderer-free | 8/8 | 2.25 s | 0.34 s | 26.17 tokens/s |
| Qwen final balanced workspace | 8/8 | 2.27 s | 0.29 s | 25.85 tokens/s |

Qwen's explicit cold warm-up reported 5.44 s of model load time. The balanced comparison reused a resident model, so its 24.78 ms load sample is warm. Peak sampled RSS for the dedicated Ollama process and its runner was about 1.72 GiB without a test browser and 1.74 GiB in the balanced comparison. Minimum available host RAM was about 2.09 GiB and 1.55 GiB, respectively. RSS can include shared pages. These point-in-time measurements do not isolate every other running process.

The eight fixed inputs cover English, Hinglish, summarization, multi-item extraction, a JSON schema, missing data, a short code explanation and a three-step plan. The scripts measure first token with Ollama's stream and validate the extraction evidence. Rubric results indicate whether output met these checks on the fixed inputs. They do not establish general model accuracy. The workspace displays completed responses through a cancellable asynchronous lifecycle.

## Reproduce

```powershell
backend/.venv/Scripts/python.exe scripts/benchmarks/local_model.py --model qwen3:1.7b
python scripts/benchmarks/local_model.py --balanced --model qwen3:1.7b
backend/.venv/Scripts/python.exe scripts/benchmarks/verify_loopback.py
```

JSON benchmark cases are stored in `test-output/part-02/benchmarks`. A separate real request took 9.22 s and completed. Across 37 TCP snapshots, the ACTOVYN backend, dedicated Ollama listener and their child processes had at most seven established loopback sockets and zero established non-loopback sockets. No firewall rules were changed. This was a sampled observation of the tested processes and run.
