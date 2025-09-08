from flask import Flask, render_template, request, jsonify
import re
import os
import pandas as pd
from collections import defaultdict, Counter
from pybktree import BKTree
from khmernltk import word_tokenize

app = Flask(__name__)

######## 1. Levenshtein Distance ########
def levenshtein_distance(s1, s2):
    if s1 == s2:
        return 0
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)
    previous_row = list(range(len(s2) + 1))
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insert = previous_row[j + 1] + 1
            delete = current_row[j] + 1
            substitute = previous_row[j] + (c1 != c2)
            current_row.append(min(insert, delete, substitute))
        previous_row = current_row
    return previous_row[-1]

######## 2. Load Khmer Dictionary ########
def load_khmer_dict(path):
    word_freq = {}
    if not os.path.exists(path):
        print(f"Error: Dictionary file not found at {path}.")
        return {}
    with open(path, encoding='utf-8', errors='ignore') as f:
        for line in f:
            parts = line.strip().split(',')
            if len(parts) >= 1:
                word = parts[0].strip()
                freq = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 1
                word_freq[word] = freq
    return word_freq

######## 3. Train Trigram Language Model ########
def train_ngram_model(corpus_path):
    model = defaultdict(Counter)
    word_counts = Counter()
    if not os.path.exists(corpus_path):
        print(f"Error: Corpus file not found at {corpus_path}.")
        return model, word_counts
    with open(corpus_path, encoding='utf-8') as f:
        text = f.read()
        sentences = re.split(r'[។!?]', text)
        for sentence in sentences:
            tokens = word_tokenize(sentence.strip())
            if not tokens:
                continue
            padded_tokens = ["<s>", "<s>"] + tokens + ["</s>", "</s>"]
            for i in range(len(padded_tokens) - 2):
                w1, w2, w3 = padded_tokens[i], padded_tokens[i+1], padded_tokens[i+2]
                model[(w1, w2)][w3] += 1
                word_counts[w3] += 1
    return model, word_counts

######## 4. Tokenization ########
def segment_khmer_text(text):
    tokens = []
    for token in word_tokenize(text):
        parts = re.findall(
            r'\d[\d,.]*\d|'                          # Numbers like 1,000.50
            r'[\u17E0-\u17E9]+|'                     # Khmer digits ០១២៣...
            r'[\u1780-\u17FF]+|'                     # Khmer words
            r'[a-zA-Z]+|'                            # Latin words
            r'[«»()\/—…!?]+|'                        # Symbols including ?, !, …
            r'[\u17D4-\u17DB\u17F0-\u17F9៖។៕៘]+|'   # Khmer punctuation
            r'[^\w\s\u1780-\u17FF]|'                 # Other special symbols
            r'\s+',                                  # Whitespace
            token
        )
        tokens.extend(parts)
    return tokens

######## 5. Skip Symbols ########
def is_valid_symbol_or_number(token):
    return bool(re.match(
        r'^('
        r'\s+'
        r'|[\u17E0-\u17E9]+'
        r'|[\u17D4-\u17DB\u17F0-\u17F9៖។៕៘«»()\/—…!?]'
        r'|[\d][\d,.]*[\d]'
        r')$', token))

######## 6. Configuration ########
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DICT_PATH = os.path.join(BASE_DIR, 'data', 'Cleaned_data', 'Khmer_Dictionary.txt')
CORPUS_PATH = os.path.join(BASE_DIR, 'data', 'Corpus', 'corpus.txt')

khmer_dict = load_khmer_dict(DICT_PATH)
ngram_model, word_counts = train_ngram_model(CORPUS_PATH)
VOCAB_SIZE = len(khmer_dict)
bk_tree = BKTree(levenshtein_distance, list(khmer_dict.keys()))

NGRAM_WEIGHT = 6.0
FREQUENCY_WEIGHT = 3.0
EDIT_DISTANCE_PENALTY = 1.0
SCORE_THRESHOLD = 0.2

######## 7. Correction ########
def get_ngram_score(w1, w2, w3, smoothing_lambda=1):
    bigram_count = sum(ngram_model[(w1, w2)].values())
    trigram_count = ngram_model[(w1, w2)][w3]
    if bigram_count + smoothing_lambda * VOCAB_SIZE > 0:
        return (trigram_count + smoothing_lambda) / (bigram_count + smoothing_lambda * VOCAB_SIZE)
    else:
        total_words = sum(word_counts.values())
        return (word_counts[w3] + smoothing_lambda) / (total_words + smoothing_lambda * VOCAB_SIZE + 1e-9)

def rank_candidate(prev2, prev1, candidate, original_word):
    ngram_score = get_ngram_score(prev2, prev1, candidate)
    edit_dist = levenshtein_distance(original_word, candidate)
    frequency = khmer_dict.get(candidate, 1)
    denominator = (edit_dist * EDIT_DISTANCE_PENALTY) + 0.1
    return (ngram_score * NGRAM_WEIGHT + frequency * FREQUENCY_WEIGHT) / denominator

def generate_candidates(word, max_distance=2):
    matches = bk_tree.find(word, max_distance)
    return [w for dist, w in matches if w.strip()]

def correct_word_in_context(prev2, prev1, word):
    candidates = generate_candidates(word)
    if not candidates:
        candidates = generate_candidates(word, max_distance=3)
    if not candidates:
        return word
    ranked = sorted(candidates, key=lambda w: -rank_candidate(prev2, prev1, w, word))
    top_candidate = ranked[0]
    top_score = rank_candidate(prev2, prev1, top_candidate, word)
    if top_candidate != word and top_candidate.strip() != "" and top_score > SCORE_THRESHOLD:
        return top_candidate
    return word

def is_khmer_word(word):
    return bool(re.match(r'^[\u1780-\u17FF]+$', word))

def correct_sentence(sentence):
    tokens = segment_khmer_text(sentence)
    corrected = []
    corrections = []
    prev2 = "<s>"
    prev1 = "<s>"

    for token in tokens:
        # Keep whitespace and all symbols/valid tokens unchanged
        if re.match(r'\s', token) or is_valid_symbol_or_number(token):
            corrected.append(token)
            continue

        original = token
        best = original

        if is_khmer_word(original) and original not in khmer_dict:
            corrected_word = correct_word_in_context(prev2, prev1, original)
            if corrected_word != original:
                best = corrected_word
                corrections.append({"original": original, "corrected": best})

        corrected.append(best)
        prev2, prev1 = prev1, best

    return ''.join(corrected), corrections

def correct_paragraph(paragraph):
    lines = paragraph.split('\n')  # Keep line breaks
    corrected_lines = []
    all_corrections = []

    for line in lines:
        corrected_line, corrections = correct_sentence(line)
        corrected_lines.append(corrected_line)
        all_corrections.extend(corrections)

    return '\n'.join(corrected_lines), all_corrections

######## 8. Routes ########
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/ajax_correct', methods=['POST'])
def ajax_correct():
    text = request.form['text']
    if not text.strip():
        return jsonify({
            'corrected': '',
            'suggestions': '',
            'highlights': []
        })

    corrected_text, correction_log = correct_paragraph(text)

    # Build suggestions text
    suggestions = '<br>'.join(
        [f"{item['original']} → {item['corrected']}" for item in correction_log]
    ) if correction_log else 'គ្មានការកែតម្រូវ។'

    # Build highlights array with both original + corrected
    highlights = [
        {"original": item["original"], "corrected": item["corrected"]}
        for item in correction_log
    ]

    return jsonify({
        'corrected': corrected_text,
        'suggestions': suggestions,
        'highlights': highlights
    })


@app.route('/save_history', methods=['POST'])
def save_history():
    text = request.form.get('text', '')
    feedback = request.form.get('feedback', '')
    try:
        with open(os.path.join(BASE_DIR, 'history.txt'), "a", encoding='utf-8') as f:
            f.write(f"Timestamp: {pd.Timestamp.now()}\nText: {text}\nFeedback: {feedback}\n---\n")
        return jsonify({'status': 'success'})
    except Exception as e:
        app.logger.error(f"Error saving history: {e}")
        return jsonify({'status': 'error', 'message': str(e)})

######## 9. Launch ########
if __name__ == '__main__':
    for path in [DICT_PATH, CORPUS_PATH]:
        if not os.path.exists(path):
            print(f"Warning: Missing: {path}")
    app.run(debug=True)
    
    
@app.route('/ajax_correct', methods=['POST'])
def ajax_correct():
    text = request.form['text']
    corrected_text, correction_log = correct_paragraph(text)
    return jsonify({
        'corrected': corrected_text,
        'suggestions': [
            f"{item['original']} → {item['corrected']}"
            for item in correction_log
        ]
    })
