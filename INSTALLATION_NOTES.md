# Installation Notes & Compatibility Issues

During the setup of the virtual environment for Gruha Alankara, the following compatibility issues were encountered:

1. **Strict Version Compatibility (Python 3.12+)**:
   Initially, the `requirements.txt` specified strict, older versions for some libraries:
   - `transformers==4.35.0`
   - `langchain==0.0.335`
   - `gTTS==2.4.0`
   
   On newer Python versions (such as Python 3.12), pre-built binary wheels for these specific older versions are often unavailable. When `pip` falls back to building the package from source, it fails because it requires the **Rust compiler (Cargo)** to compile underlying dependencies like `tokenizers` and `pydantic-core`.

2. **Resolution**:
   To resolve this issue and maintain a smooth installation process without requiring users to install Rust build tools, the strict version pins were removed from `requirements.txt`.
   - `transformers`
   - `langchain`
   - `gTTS`
   
   By allowing `pip` to resolve the latest compatible versions, modern pre-built binary wheels are downloaded, resulting in a successful installation.

3. **PyTorch Warning**:
   Upon importing `transformers`, a warning may appear: `PyTorch was not found.` `transformers` can be imported without its deep learning backend, but for actual AI model inference later in the project, `torch` (or `tensorflow`) will need to be installed. We recommend installing `torch` if AI model processing is executed locally.
