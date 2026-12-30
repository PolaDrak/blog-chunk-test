"""Split blog posts into chunks and look for things that could confuse an AI.

How to run it:
    python blog_chunk_check.py before     (now)
    python blog_chunk_check.py after      (after you change the posts)

It only reads the public posts. It never changes the site.
Each run gets its own folder, so "after" does not overwrite "before".
"""
import csv
import json
import re
import sys
import time
import unicodedata
import urllib.request
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

# ---------------------------------------------------------------
# 1. YOUR RULES. This is the part to change.
# ---------------------------------------------------------------

SITE = "https://theeudemonia.com"

# The last part of each post's address, and the chunk sizes to try (in tokens).
# 500 is the main size. 300 and 800 show whether the result changes with size.
POSTS = {
    "kolokytha-sto-fourno-me-prosouto-kai-graviera": [300, 500, 800],
    "manitaropita-2": [300, 500, 800],
    "malakes-bares-vromis-choris-psisimo-me-apoxirameni-fraoula-sokolata-kai-xysma-mantarini": [300, 500, 800],
    # The interview from the test is not listed, because its address contains
    # the name of the person who gave it.
}

# Headings that say nothing on their own. This is only a starting suggestion.
GENERAL_HEADINGS = ["Υλικά", "Εκτέλεση", "Σημειώσεις"]

# A line that is all bold and has at most this many words may be a fake heading.
BOLD_HEADING_MAX_WORDS = 12

# Tokens are ESTIMATED: number of characters divided by this number.
# 2.4 comes from counting the 4 posts of the test with a real OpenAI tokenizer
# (o200k_base), which gave 2.3 to 2.7. Other AI models count differently: an
# older one (cl100k_base) gave about 1.2, so twice as many tokens.
CHARS_PER_TOKEN = 2.4

# Seconds to wait between downloads. The site's robots.txt asks for 30.
WAIT_SECONDS = 30

# Parts of the recipe card that are buttons or stars, not text.
SKIP_CLASSES = ["wpzoom-recipe-card-pinit", "wpzoom-recipe-card-print-link",
                "recipe-card-rating-wrap"]

# Ingredients are often all bold, but they are not headings.
NOT_HEADING_CLASSES = ["ingredient-item-name"]


# ---------------------------------------------------------------
# 2. GET THE POST. Download it once, then use the saved copy.
# ---------------------------------------------------------------

def get_post(slug, folder):
    saved = folder / "posts" / f"{slug}.json"
    if not saved.exists():
        if get_post.downloaded:
            print(f"Waiting {WAIT_SECONDS} seconds before the next download...")
            time.sleep(WAIT_SECONDS)
        url = f"{SITE}/wp-json/wp/v2/posts?slug={slug}&_fields=title,content"
        request = urllib.request.Request(url, headers={"User-Agent": "blog-chunk-check"})
        with urllib.request.urlopen(request, timeout=60) as answer:
            found = json.load(answer)
        get_post.downloaded = True
        if not found:
            sys.exit(f"No post found for: {slug}")
        saved.parent.mkdir(parents=True, exist_ok=True)
        saved.write_text(json.dumps(found[0], ensure_ascii=False), encoding="utf-8")
    post = json.loads(saved.read_text(encoding="utf-8"))
    return unescape(post["title"]["rendered"]), post["content"]["rendered"]


get_post.downloaded = False


# ---------------------------------------------------------------
# 3. READ THE HTML. Turn it into a simple list of blocks:
#    headings, pieces of text, and images.
# ---------------------------------------------------------------

class PostReader(HTMLParser):
    NEW_BLOCK = {"p", "li", "div", "figure", "figcaption", "blockquote", "ul", "ol",
                 "table", "tr", "td", "th", "h1", "h2", "h3", "h4", "h5", "h6"}
    NOT_TEXT = {"script", "style", "svg"}

    def __init__(self):
        super().__init__()
        self.blocks = []
        self.text = ""        # text of the block we are in
        self.normal = ""      # the part of that text that is NOT bold
        self.level = 0        # 1 to 6 inside a heading, otherwise 0
        self.bold = 0
        self.can_be_heading = True
        self.skip_tag = None  # set while we are inside something to ignore
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = (attrs.get("class") or "").split()
        if self.skip_tag:
            self.skip_depth += tag == self.skip_tag
            return
        if tag in self.NOT_TEXT or any(c in SKIP_CLASSES for c in classes):
            self.finish_block()
            self.skip_tag, self.skip_depth = tag, 1
            return
        if tag in self.NEW_BLOCK:
            self.finish_block()
            self.can_be_heading = not any(c in NOT_HEADING_CLASSES for c in classes)
        if re.fullmatch("h[1-6]", tag):
            self.level = int(tag[1])
        elif tag in ("strong", "b"):
            self.bold += 1
        elif tag == "br":
            self.handle_data(" ")
        elif tag == "img":
            self.blocks.append({"kind": "image", "alt": (attrs.get("alt") or "").strip(),
                                "file": (attrs.get("src") or "").split("/")[-1]})

    def handle_startendtag(self, tag, attrs):   # tags such as <br/> and <path/>
        if tag in ("br", "img"):
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if self.skip_tag:
            self.skip_depth -= tag == self.skip_tag
            if self.skip_depth == 0:
                self.skip_tag = None
            return
        if tag in self.NEW_BLOCK:
            self.finish_block()
        if re.fullmatch("h[1-6]", tag):
            self.level = 0
        elif tag in ("strong", "b"):
            self.bold = max(0, self.bold - 1)

    def handle_data(self, data):
        if not self.skip_tag:
            self.text += data
            if not self.bold:
                self.normal += data

    def finish_block(self):
        text = " ".join(self.text.split())
        if text:
            self.blocks.append({
                "kind": "heading" if self.level else "text",
                "level": self.level,
                "text": text,
                "bold": not self.normal.strip() and self.can_be_heading,
            })
        self.text = self.normal = ""


def read_blocks(html):
    reader = PostReader()
    reader.feed(html)
    reader.close()
    reader.finish_block()
    return reader.blocks


# ---------------------------------------------------------------
# 4. MAKE THE CHUNKS. Fill a chunk until it is full, then start the
#    next one, even in the middle of a section.
# ---------------------------------------------------------------

def count_tokens(text):
    return round(len(text) / CHARS_PER_TOKEN)


def add_parents(blocks, title):
    """Give each block the list of headings above it, starting with the post title."""
    open_headings = []   # pairs of (level, text)
    result = []
    for block in blocks:
        if block["kind"] == "image":
            continue
        if block["kind"] == "heading":
            open_headings = [h for h in open_headings if h[0] < block["level"]]
        path = [title]
        for _, text in open_headings:
            if text not in path:      # the recipe card repeats the title
                path.append(text)
        result.append({**block, "parents": path})
        if block["kind"] == "heading":
            open_headings.append((block["level"], block["text"]))
    return result


def make_chunks(blocks, size):
    chunks, current, used = [], [], 0
    for block in blocks:
        pieces = [block["text"]]
        if count_tokens(block["text"]) > size:   # too long: cut it at sentences
            pieces = re.split(r"(?<=[.;!?…])\s+", block["text"])
        for piece in pieces:
            tokens = count_tokens(piece)
            if current and used + tokens > size:
                chunks.append(current)
                current, used = [], 0
            current.append({**block, "text": piece})
            used += tokens
    if current:
        chunks.append(current)
    return chunks


def write_chunks(chunks, path, with_headings):
    lines = []
    for number, chunk in enumerate(chunks, 1):
        text = "\n".join(piece["text"] for piece in chunk)
        if with_headings:
            text = " > ".join(chunk[0]["parents"]) + "\n\n" + text
        lines.append(f"===== CHUNK {number} (about {count_tokens(text)} tokens) =====\n{text}\n")
    path.write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------
# 5. LOOK FOR PROBLEMS.
# ---------------------------------------------------------------

def simple(text):
    """Lower case, no accents, no punctuation at the end: 'Υλικά:' -> 'υλικα'."""
    letters = unicodedata.normalize("NFD", text.lower())
    letters = "".join(c for c in letters if unicodedata.category(c) != "Mn")
    return letters.strip(" .:;!")


def check_post(blocks):
    """Problems in the post itself, whatever the chunk size."""
    problems = []
    general = {simple(h) for h in GENERAL_HEADINGS}
    previous = 1   # the post title is H1
    for block in blocks:
        if block["kind"] == "image":
            if not block["alt"]:
                problems.append(("image without alt text", block["file"]))
        elif block["kind"] == "heading":
            level, text = block["level"], block["text"]
            if simple(text) in general:
                problems.append(("general heading", text))
            if level == 1:
                problems.append(("extra H1 in the post", text))
            if level > previous + 1:
                problems.append((f"skipped level: H{previous} to H{level}", text))
            previous = level
        elif block["bold"] and len(block["text"].split()) <= BOLD_HEADING_MAX_WORDS:
            problems.append(("bold line that may be a heading", block["text"]))
    return problems


def check_chunks(chunks):
    """Problems that appear only because of where the text was cut."""
    problems = []
    for number, chunk in enumerate(chunks, 1):
        if number > 1 and chunk[0]["kind"] != "heading":
            problems.append((number, "starts in the middle of a section",
                             "section: " + chunk[0]["parents"][-1]))
        if chunk[-1]["kind"] == "heading":
            problems.append((number, "heading cut off from its text", chunk[-1]["text"]))
    return problems


# ---------------------------------------------------------------
# 6. RUN EVERYTHING and save the results.
# ---------------------------------------------------------------

def main():
    run_name = sys.argv[1] if len(sys.argv) > 1 else "before"
    folder = Path(run_name)
    (folder / "chunks").mkdir(parents=True, exist_ok=True)
    rows = []

    for slug, sizes in POSTS.items():
        title, html = get_post(slug, folder)
        blocks = read_blocks(html)
        found = check_post(blocks)
        rows += [[title, "", "", problem, detail] for problem, detail in found]

        text_blocks = add_parents(blocks, title)
        total = sum(count_tokens(b["text"]) for b in text_blocks)
        print(f"\n{title}\n  about {total} tokens, {len(found)} things to look at in the post")

        for size in sizes:
            chunks = make_chunks(text_blocks, size)
            name = f"{slug[:30].strip('-')}_{size}"
            write_chunks(chunks, folder / "chunks" / f"{name}_plain.txt", False)
            write_chunks(chunks, folder / "chunks" / f"{name}_with-headings.txt", True)
            cut = check_chunks(chunks)
            rows += [[title, size, number, problem, detail] for number, problem, detail in cut]
            print(f"  size {size}: {len(chunks)} chunks, {len(cut)} things to look at in the cuts")

    # utf-8-sig helps Excel show Greek correctly
    with open(folder / "problems.csv", "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["post", "chunk size", "chunk number", "problem", "detail"])
        writer.writerows(rows)
    print(f"\nSaved in the folder '{folder}': problems.csv and the chunks.")


if __name__ == "__main__":
    main()
