# Khmer Spelling Correction System

**Automatic spell correction for Khmer language text.**

This project detects and corrects spelling errors in Khmer text using NLP techniques. It is designed to improve Khmer text quality and provide a foundation for language technology applications.

## 🧠 Features

- 🔍 Detects misspelled Khmer words
- ✍️ Suggests corrections
- 📄 Jupyter notebooks for experimentation
- 🧪 Dataset support for training and evaluation

## 📁 Repository Structure

```

├── data/                    # Sample datasets
├── notebooks/               # Jupyter notebooks demonstrating usage
├── src/                     # Source code (models, utilities)
├── tests/                   # Test scripts
├── requirements.txt         # Python dependencies
└── README.md                # This documentation

````

## 🛠️ Installation

1. Clone the repository:

```bash
git clone https://github.com/Sopheaktra34/Khmer-Spelling-Correction-System.git
cd Khmer-Spelling-Correction-System
````

2. Create and activate a virtual environment:

```bash
python3 -m venv venv
# On Linux/macOS
source venv/bin/activate
# On Windows
.\venv\Scripts\activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

## ▶️ Usage

### Run the spell correction script

```bash
python src/spell_corrector.py --input "សួស្តី ខ្មែរបទ" --output corrected.txt
```

### Use as a Python module

```python
from src.corrector import KhmerCorrector

corrector = KhmerCorrector()
corrected = corrector.correct("ខ្ញុំសរសេរ ខ្មែរ ត្រូវ")
print(corrected)
```

## 📊 Tech Stack

* Python 3.x
* Jupyter Notebook
* NLP libraries (tokenizers, custom language models)

## 🧪 Examples

Check the `notebooks/` folder for interactive examples and evaluation notebooks.

## 📚 Contributing

* 🐞 Bug fixes
* ➕ Feature improvements
* 📈 Evaluation and metrics enhancement
* 🧠 Documentation and tutorials

Follow standard GitHub workflow: create an issue → submit a PR.

## ⚖️ License

MIT License. See the `LICENSE` file for details.

## 🙌 Acknowledgments

Thanks to all contributors and users who help improve Khmer NLP tools.
