# Business glossary

**Status: proposed enterprise vocabulary, pending validation.** Definitions are proposals for this case study, not established standards. Where an external standard uses a similar term, its meaning is not assumed to match; see [industry standards catalogue](../standards/industry-standards.md). All examples are synthetic.

Concept IDs (`CON-nnn`) are stable; they are never reused or renumbered. Definitions are maintained in their individual concept files.

## Identity boundaries (proposed)

Three layers are kept distinct:

| Layer | Concepts | Answers |
| --- | --- | --- |
| Instrument identity | Financial Instrument, Security, Share Class, Fund Share Class, Derivative Contract | What is the thing, with which economic rights? |
| Listing identity | Listing | Is the instrument admitted to a market/venue under that venue's rules? |
| Trading line identity | Trading Line | Where, and in which currency, is it quoted and traded? |

- A financial instrument is not defined by where it trades. Its identity does not change when it gains or loses a listing or trading line.
- A trading line need not correspond to a formal listing (for example, trading on a venue without issuer-approved admission). Whether and how such lines are represented is an open question.
- A listing may have several trading lines (e.g. different currencies or segments).
- Not every financial instrument is a security (e.g. a bilateral derivative contract). Not every security is exchange-listed.
- Identifiers at one layer must not be assumed to resolve to another layer (see CON-038).

## 1. Instrument concepts

{CONCEPTS_1}

## 2. Market concepts

{CONCEPTS_2}

## 3. Identity concepts

{CONCEPTS_3}

## 4. Lifecycle and temporal concepts

{CONCEPTS_4}

## 5. Mastering and governance concepts

{CONCEPTS_5}
