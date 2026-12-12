"""German dictionary lookup for transcribed text. Flags words, never changes them by itself."""
import os
import re
import unicodedata

from spellchecker import SpellChecker

from appdata import resource_path, user_data_dir

# Words found in the dataset transcriptions (made by build_wordlist.py)
BUNDLED_WORDS = resource_path("assets", "training_words.txt")
# Words the user added; kept in the per-user data folder so they survive updates
USER_WORDS = os.path.join(user_data_dir(), "user_words.txt")

# a letter followed by letters or combining marks
WORD = re.compile(r"[^\W\d_](?:[^\W\d_]|[̀-ͯ])*")
LINE_BREAK_MARKS = ("-", "=", "⸗", "¬", "—")


def normalize(word):
    """Lookup form: long s becomes s, and a bar over m or n means a doubled letter."""
    word = unicodedata.normalize("NFD", word).replace("ſ", "s")
    word = re.sub("([mnMN])̄", lambda m: m[1] + m[1].lower(), word)
    return unicodedata.normalize("NFC", word).lower()


def old_spellings(word):
    """Modern forms of common 19th-century spellings (Theil, seyn, studiren)."""
    return {word.replace("th", "t"), word.replace("ey", "ei"), re.sub("ir(en|t)", r"ier\1", word)}


class WordChecker:
    def __init__(self):
        self.spell = SpellChecker(language="de", distance=1)
        for path in (BUNDLED_WORDS, USER_WORDS):
            if os.path.isfile(path):
                with open(path, encoding="utf-8") as f:
                    self._learn(f.read())

    def _learn(self, text):
        self.spell.word_frequency.load_words([normalize(w) for w in WORD.findall(text)])

    def add(self, word):
        with open(USER_WORDS, "a", encoding="utf-8") as f:
            f.write(word + "\n")
        self._learn(word)

    def is_known(self, word):
        word = normalize(word)
        return len(word) < 2 or any(w in self.spell for w in {word} | old_spellings(word))

    def unknown_words(self, text):
        """Returns [(start, end, word)] as character positions in text."""
        found, split_word = [], False
        for line in re.finditer(r"[^\n]+", text):
            words = list(WORD.finditer(line[0]))
            continues = line[0].rstrip().endswith(LINE_BREAK_MARKS)
            for i, m in enumerate(words):
                # skip both halves of a word divided across two lines
                if (i == 0 and split_word) or (i == len(words) - 1 and continues):
                    continue
                if not self.is_known(m[0]):
                    found.append((line.start() + m.start(), line.start() + m.end(), m[0]))
            split_word = continues
        return found

    def suggestions(self, word, limit=6):
        options = self.spell.candidates(normalize(word)) or set()
        options = sorted(options - {normalize(word)}, key=self.spell.word_usage_frequency, reverse=True)
        if word[:1].isupper():
            options = [o[:1].upper() + o[1:] for o in options]
        return options[:limit]
