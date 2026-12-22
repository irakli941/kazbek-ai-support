# The shop: help pages and products
Status: tested live (21 Dec 2026, the chat page answered from it in both languages)

## What people get
A believable outdoor shop to ask about: 32 help pages in English, 29 of them in Georgian too, and 52 products described in both languages. A product's name says what it is, with no made-up brand word. Three sets of products, Trail, Alpine and Summit, go with the normal route up Mount Kazbek.

## How it works
Plain files in `store/`. Each help page is a title and sections; each section has an id that is the same in both languages. Products are one JSON file, and the three sets another (`sets.json`), each naming its products.

## Rules it must follow
Every part reads it, none changes it (ADR 0008). All of it is invented.

## Edge cases
A page that exists in English only: Georgian questions are answered from the English page, in Georgian.

## Settled while grilling
- **Who checks that the Georgian says the same as the English?** A test compares section ids and the numbers in every section. Meaning beyond numbers was written side by side by the same author; the owner, who reads Georgian, sees it while labeling.
- **Why facts that look alike?** So wrong search results give wrong answers, and the test set can tell good from bad.

## Done when
The test passes and the chatbot has answered live from both languages.
