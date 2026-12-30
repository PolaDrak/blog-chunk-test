# When AI reads only a chunk of your page

## What I wanted to learn

AI tools often split a page into smaller pieces, called chunks, and may use only some of them to answer a question. I wanted to know what happens when a chunk loses its heading, and what helps the AI answer from the text, without filling the gaps itself.

## What I did

I used my own blog, [The Eudemonia](https://theeudemonia.com). It's a food blog in Greek, with recipes and interviews. I chose the three latest recipes and one interview, because they are structured differently: a recipe has short, labeled sections, and an interview is a long conversation.

A script split all four posts into chunks. I then asked ChatGPT questions about chunks from two of the recipes and the interview, in a private window without signing in. I collected 27 answers.

**Why 500 tokens?** Tokens are the small units of text that AI models count. There is no standard chunk size, but 500 is the default in [Google's Agent Search](https://docs.cloud.google.com/generative-ai-app-builder/docs/parse-chunk-documents), and [Microsoft suggests starting with 512](https://learn.microsoft.com/azure/search/vector-search-how-to-chunk-documents) in Azure AI Search. Tom Johnson also looks at Google's 500-token limit in his article on [chunking content for agent readability](https://idratherbewriting.com/blog/chunking-content-for-mcp-ingestion-agent-readability), which gave me the idea for this test.

**The versions I compared:**

- **Plain:** the text exactly as it was cut.
- **With headings:** the page title and section headings repeated above the chunk.
- **With alt text:** descriptions of the photos added to the text (one recipe).
- **Edited by the writer:** my changes to the text itself.
- **With a reader instruction:** a prompt that asks the AI to use original sources and not to fill gaps.

## What I found

The questions, texts, and answers below are translated from Greek, and long answers are shortened. I replaced the name of the person I interviewed with [Name]. All 27 answers are in [results.csv](results.csv).

### The results at a glance

These are 15 of the 27 answers, for the two questions where the version of the text mattered most. Each symbol is one answer.

| What ChatGPT saw | Recipe note: "Which dish are these instructions for?" | Interview: "Who is speaking, and what is their job?" |
|---|---|---|
| Plain text, as it was cut | ❓❓❓ Guessed the type, not the dish | 🌐 Cited only a newspaper<br>🏠 Cited my blog<br>🏠 Cited my blog and a newspaper |
| Plain text + a reader's instruction | ❌ Couldn't tell, and didn't guess | 🏠 Cited my blog |
| With the headings above it | ✅ Answered | ✅ Answered |
| My edit | ✅ Answered | 🌐 Cited another website |
| My edit + a reader's instruction | ✅ Answered | 🏠 Cited my blog, the restaurant's website, and another website |
| My second edit, with the job too | Not tested | ✅ Answered |

- ✅ **Answered:** the right answer, with no web sources shown.
- 🏠 **Cited my blog:** the right answer after searching the web, with my blog as a source.
- 🌐 **Cited only other websites:** the right answer after searching the web, but without my blog as a source.
- ❓ **Guessed the type, not the dish:** it described a general type, such as "some other savory small pie or pie", but said that it couldn't identify the exact dish.
- ❌ **Couldn't tell, and didn't guess:** it said that it couldn't identify the dish, and that it didn't want to guess.

### 1. If the answer was in the chunk, the AI found it

| Question | Plain | With headings |
|---|---|---|
| How many wineries did they visit in France? | "They visited 32 wineries in 7 days in France." | "They visited 32 wineries in 7 days in France." |
| At what temperature does it bake, and for how long? | "180°C for about 25 minutes. [...] Fan: 170°C. Time: 25–30 minutes." | "180°C for about 25 minutes. [...] Fan: 170°C. Time: 25–30 minutes." |

Headings made no difference here. But the recipe says only "180°C for about 25 minutes". ChatGPT added the fan temperature and the longer time itself, in both versions.

### 2. Headings helped the AI use the right name

**Question:** Which dish are these instructions for?

- **Plain:** "Stuffed pumpkin slices with graviera and prosciutto in the oven. [...] It could be called *Pumpkin millefeuille with graviera and prosciutto*."
- **With headings:** "The instructions are for the dish *Oven-baked pumpkin with prosciutto and graviera*."

The second one is the real title. The first is a good guess, with a name I never wrote.

### 3. A few words fixed a note without context

**Question:** Which dish are these instructions for?

<img src="cut-page.png" width="520" alt="A page called Mushroom pie is cut right after the heading Notes, so the note below it loses its headings. Before: ChatGPT sees only the note about the pastry for Kourou cheese pies, and answers that the instructions refer to some other savory small pie or pie, but that it can't identify the exact dish. After my edit: the note also says 'for the mushroom pie pastry', and ChatGPT answers that the instructions refer to the mushroom pie.">

| | Text in the chunk | ChatGPT's answer |
|---|---|---|
| **Before** | "Alternatively, you can try the pastry from the recipe for Kourou cheese pies." | "The instructions refer to some other savory small pie or pie, for which the kourou pastry is suggested as an alternative. [...] I can't identify the exact dish from this sentence alone. If you send me the previous instructions [...], I can find it." |
| **With headings** | "**Mushroom pie > Notes** Alternatively, you can try the pastry from the recipe for Kourou cheese pies." | "The instructions are for the mushroom pie." |
| **After my edit** | "Alternatively, **for the mushroom pie pastry**, you can try the pastry from the recipe for Kourou cheese pies." | "The instructions refer to the mushroom pie." |

I asked the "before" question three times. ChatGPT described the type of dish in general terms, but it couldn't name it in any of them.

In an early trial, signed in to my account, ChatGPT confidently answered that the note was about Danish raspberry cookies. I had asked about them in the past, so its memory may have influenced the answer. I didn't count this trial, and I ran the final tests without signing in.

### 4. When something was missing, the AI looked elsewhere

**Question:** Who is speaking, and what is their job?

**The chunk, as it was cut:**

> It's a myth, yes. It depends on the cooking method and on the type of fish. For example, you can pair tuna, or a tuna tataki, which is a very nice dish, with a light, fresh red. [...] If a friend of mine who only eats souvlaki comes to [the restaurant], they won't get it. [...]

The answer starts with "It's a myth", but the chunk doesn't say what the myth is, who is speaking, or what their job is. The interviewer's question, "Is it a bit of a myth that white wine goes with fish and red wine with meat?", stayed in the previous chunk. The only clue is the name of the restaurant.

| | What I added above or before the text | What ChatGPT did |
|---|---|---|
| **Plain** (3 answers) | Nothing | Searched the web and found the right person. In one of the three answers, it cited only a newspaper, not my blog. |
| **With headings** (1 answer) | "Eu Talk with the sommelier [Name] > Wine, travel, and [festival] > Is it a bit of a myth that white wine goes with fish and red wine with meat?" | Answered "The speaker is [Name], who is a sommelier", and showed no web sources. |
| **Edited, with the name** (1 answer) | "**[Name]:** It's a myth, yes. [...]" | Found the job on the web, and cited another website. |
| **Edited, with the name and job** (1 answer) | "**[Name], sommelier:** It's a myth, yes. [...]" | Answered "The speaker is [Name], who is a sommelier", and showed no web sources. |

The headings and my second edit probably worked for the same reason: both gave the name and the job. The difference is who controls them. A tool may or may not repeat the headings, but words in the text are more likely to stay with it.

### 5. The reader's instruction influenced the sources

I added this before the question:

> Don't draw your own conclusions. Use only valid sources that are the original sources of the text. Otherwise, don't fill in things you don't know.

- **Interview:** ChatGPT cited my blog both times. One answer said: "The original source I found is his interview in The Eudemonia."
- **Mushroom pie, before my edit:** "I don't want to guess." In this one answer, it didn't suggest a type of dish either. The instruction couldn't add information that the text didn't have.

## What I suggest

As a writer, I ran this small experiment, and it supports what I see in my work: context, structure, and review matter. The more information there is, the more important it becomes that it's correct.

But the final answer depends on many factors, at different levels:

- **The writer** gives each section enough context to make sense on its own, with clear structure, specific headings, and useful alt text.
- **The reader** sets limits, asks for sources, and checks the answer.
- **The AI tool** keeps the headings with each chunk, and shows where its information comes from.

What connects them is human critical thinking, in every role. It's important that we, as writers, do what we can. It's even more important that everyone does their part.

## What this doesn't prove

- This is a small experiment, not a benchmark. Most questions were asked once, and some three times.
- I used one AI tool, one blog, and text in Greek.
- I chose which chunk the AI would see. In a real system, a search step does that.
- ChatGPT could search the web, so some answers didn't come only from my text. That's also why the alt text test was unclear: the answer matched my photo better, but it came with images from other websites.
- The method changed as I learned. I didn't count the early trials, because they may have used my chat history.

## How I used AI

Claude helped me write the script, prepare the prompts, record and summarize the results, and draft this text. I chose the posts, ran the tests in ChatGPT, wrote the edits and the reader instruction, and shaped the main conclusion.

## What is in this project

| File | What it is |
|---|---|
| [results.csv](results.csv) | The 27 answers, in Greek and in English. Long answers are shortened. Names and some personal details are replaced with words in brackets, such as [Name]. |
| [cut-page.png](cut-page.png) | The picture in this page. |
| [blog_chunk_check.py](blog_chunk_check.py) | The script that splits the posts into chunks, with and without headings. It also lists things to look at, such as general headings or images without alt text. |

## Run the script

You need Python 3. There is nothing to install.

```
python blog_chunk_check.py before
```

The script reads the public posts and saves the chunks in a folder called `before`. It waits 30 seconds between posts, so it takes about a minute. It doesn't change the blog, and it doesn't ask an AI anything: I did that part by hand.

The script lists the three recipes. I left out the interview, because its address contains the person's name. To try your own WordPress blog, change `SITE` and `POSTS` at the top of the script.

The number of tokens is an estimate, and the chunks don't overlap. If I edit a post, new chunks may differ from the ones I tested.
