# Why these principles

flow helps people who do not write code develop and maintain a software project over the long term, with the help of several AIs.

The greatest risk in such a project is rarely one large mistake. It is the steady build-up of small problems that nobody notices: an AI takes a shortcut to finish sooner, or a fix adds a patch next to a problem instead of removing its cause. After a few months the project becomes too complex for any AI to read in full. From then on, every change risks breaking something elsewhere, and the project can no longer move forward. This is why flow 2.x was retired.

The software industry faced the same problem long before AIs and developed practices that keep a project healthy. flow adopts some of them as its principles. What each principle requires, where it comes from and how it is checked are listed in the principles table on the rules page. This page explains only why each principle is needed.

flow chose these principles with one property of AIs in mind: an AI does not remember earlier conversations and knows only what it has read in the current one. The project itself must therefore stay clear and readable at all times, and every rule must actually be checked, not merely written down.

When two principles conflict, the order set on the rules page decides.

## 1

**What goes wrong without it.** Each part is designed separately, at the moment it is built. The parts then do not fit together, and the gaps are filled with patches. flow experienced this directly: parts built one at a time had to be joined with extra code that later failed in ways no one could trace.

**Why it matters when AIs build.** An AI builds whatever is in front of it, and builds it quickly. Without a written design, the next AI cannot know what the previous one intended, and each part follows a different idea. A written design is what allows many AIs, across many conversations, to build one coherent product.

**How it protects the project.** A design is cheap to change on paper and expensive to change in code. A wrong direction found in the plan costs minutes; found after building, it costs a rewrite. For this reason flow shows the whole plan before anything is built, and when one part turns out not to fit, it stops and revises the design instead of patching that part.

## 2

**What goes wrong without it.** New features are added to whichever module is already open. The module grows until no AI can read it in full. flow's board page grew to thousands of lines in a single file this way, and its server and AI list each took on several jobs.

**Why it matters when AIs build.** An AI can safely change only what it understands. A module with one job can be read completely before it is changed. A module with four jobs cannot, so the AI changes one part without knowing what the other parts expect of it.

**How it protects the project.** When each module has one job, there is one reason to change it and one place to look for a problem, and changes stay inside the module instead of spreading.

## 3

**What goes wrong without it.** Modules take shortcuts: one reads another's files directly, or two modules call each other in a loop. Each shortcut is small, but together they form a tangle in which nothing can be changed on its own. The first measurement of flow found 11 calls that no module card mentioned and two loops of modules calling each other.

**Why it matters when AIs build.** An AI uses the nearest thing that works. It cannot know that the file it reads belongs to another module that may change its format next week. The `uses` line on each module card shows where the boundaries are.

**How it protects the project.** With clear boundaries, a module can be rewritten without touching the others, and a problem stays where it starts.

## 4

**What goes wrong without it.** Two copies of the same fact gradually diverge. An AI updates one copy and later relies on the other. flow met this repeatedly: the upload size limit was written in three places, and a copy of the module notes in the manual described code that had changed earlier the same day.

**Why it matters when AIs build.** An AI updates the place it is looking at. It rarely knows that a second copy exists, so that copy goes out of date without anyone noticing, and the next AI reads the outdated one.

**How it protects the project.** When each fact is kept in one place, changing it takes one edit, and nothing else can contradict it.

## 5

**What goes wrong without it.** Either copies multiply until one fix has to be made in five places, or, the opposite, a shared component is created too early, before anyone knows what the uses have in common, and every caller then needs its own special case inside it.

**Why it matters when AIs build.** AIs both copy freely and generalise eagerly. This principle sets a clear point: share the code at the third occurrence, not before and not later.

**How it protects the project.** Repetition is easy to remove. A wrong shared component is costly, because everything depends on it ("duplication is far cheaper than the wrong abstraction"). This is about lines that merely look alike: a part that does the same job as one already there falls under principle 6 and is never made a second time.

## 6

**What goes wrong without it.** Each AI invents its own version of the same thing. flow's kinds of things grew to 12 separate roots before anyone noticed; most were the same few ideas under different names. It happens on the screen too: a plan once gave the chat its own model picker and left the settings page the old one, so every later change would have been made twice, and the two would have looked and behaved differently.

**Why it matters when AIs build.** An AI does not know which parts and kinds earlier AIs created unless they are written down and it is told to look there first. Making a new one beside the old also feels safer, because nothing that works is touched; the cost comes later.

**How it protects the project.** With few roots and many derived kinds, everything of one kind behaves the same way, and a rule set once on a parent applies to all of its children. With one set of parts, improving a part improves every place that uses it.

## 7

**What goes wrong without it.** A function is changed while the places that call it still expect the old behaviour. Most of what broke in flow broke this way.

**Why it matters when AIs build.** An AI reads the function it was asked about, not the twenty places that use it, unless a rule requires it to look.

**How it protects the project.** A change counts as finished only when everything that depends on it has been updated, so nothing is left half-changed for the next conversation to stumble over.

## 8

**What goes wrong without it.** Settings, switches and branches added "just in case" pile up. Each one is more to read and one more thing that can break. flow has removed unused effort levels, branches for old formats and settings no one ever used.

**Why it matters when AIs build.** AIs tend to add one more option. Every addition is something the next AI must read and understand before it can change anything.

**How it protects the project.** Less code means less to read and less to break, and the project stays small enough for an AI to understand as a whole.

## 9

**What goes wrong without it.** A file becomes too long for an AI to read in one pass, and the AI changes a part it has not read.

**Why it matters when AIs build.** An AI reads a long file in pieces and loses the connections between them.

**How it protects the project.** A short file can be read in full, so every change is made by someone who has seen the whole file.

## 10

**What goes wrong without it.** All tests pass while the real product fails. flow's earlier tests used simulated AIs; they passed, and the problems were found by the owner instead.

**Why it matters when AIs build.** An AI that wrote the code tends to write tests that agree with it, including its mistakes.

**How it protects the project.** A test that describes what the user actually needs catches any change that breaks it, whoever made the change.

## 11

**What goes wrong without it.** A program makes decisions on the AI's behalf and decides wrongly when something new happens. flow 2.x let programs drive the work and had to be discarded entirely.

**Why it matters when AIs build.** An AI can understand meaning; a program can only match patterns. A program that judges meaning fails without warning the first time the wording changes.

**How it protects the project.** Judgements are made where they can be explained and reviewed, and programs stay simple enough to trust.

## 12

**What goes wrong without it.** When a conversation ends, everything since the last save is lost. A branch kept separate for too long can no longer be merged back.

**Why it matters when AIs build.** Conversations end, get compressed or move to another AI. The commits are what the next AI continues from.

**How it protects the project.** Every state can be found and undone, and no more than one piece of work is ever lost.
