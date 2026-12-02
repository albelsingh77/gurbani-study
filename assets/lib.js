/* Library index: one entry per question. Adding a question = adding its pages in q/<id>/ and an entry here.
   Text only: site.js escapes every value before it reaches the page. */
window.LIB = {
  questions: [
    {
      id: "hukam",
      n: 1,
      title: "If everyone is already within Hukam, why are we asked to walk in it?",
      source: "Jap, pauris 1 and 2, with pauris 20, 33 and 38",
      lines: ["ਹੁਕਮਿ ਰਜਾਈ ਚਲਣਾ ਨਾਨਕ ਲਿਖਿਆ ਨਾਲਿ ॥੧॥", "ਹੁਕਮੈ ਅੰਦਰਿ ਸਭੁ ਕੋ ਬਾਹਰਿ ਹੁਕਮ ਨ ਕੋਇ ॥"],
      where: ["Jap, pauri 1, SGGS Ang 1", "Jap, pauri 2, SGGS Ang 1"],
      pages: [
        { s: "Tension", t: "Two lines that seem to disagree", g: "ਸਚਿਆਰਾ",
          prompt: "If the first pauri is not asking how to get into Hukam, what exactly is it asking to change?" },
        { s: "Hinge", t: "The hinge is ਜੇ ਬੁਝੈ", g: "ਜੇ ਬੁਝੈ",
          prompt: "Can someone be wholly within Hukam and still speak as though they were the centre? Where do you hear that voice in yourself?" },
        { s: "Walking", t: "What cannot be secured, and what walking asks", g: "ਹੁਕਮਿ ਰਜਾਈ ਚਲਣਾ",
          prompt: "Which of your own practices do you quietly expect to guarantee a result? What would it mean to keep the practice and drop the guarantee?" },
        { s: "Objections", t: "Three objections the text answers", g: "ਭਵਾਈਅਹਿ",
          prompt: "Where do you use “it is all Hukam” to settle things for yourself, but not when someone else is the one who erred?" },
        { s: "Practice", t: "The wall, effort and the scribe’s page", g: "ਕੂੜੈ ਪਾਲਿ",
          prompt: "When you correct a mistake, which part of you wants to be seen correcting it?" },
        { s: "Resolution", t: "Our present resolution", g: "ਹਉਮੈ ਕਹੈ ਨ ਕੋਇ", prompt: "" }
      ]
    }
  ],

  /* Terms as used in the readings, with the pages that dig into them: [questionId, page] */
  terms: [
    { g: "ਹੁਕਮ", e: "Hukam, and its forms ਹੁਕਮੁ, ਹੁਕਮਿ, ਹੁਕਮੀ, ਹੁਕਮੈ", refs: [["hukam", 2], ["hukam", 3]] },
    { g: "ਸਚਿਆਰਾ", e: "becoming truthful", refs: [["hukam", 1]] },
    { g: "ਕੂੜੈ ਪਾਲਿ", e: "the wall of falsehood", refs: [["hukam", 1], ["hukam", 5]] },
    { g: "ਬੁਝੈ", e: "understands, recognises", refs: [["hukam", 2]] },
    { g: "ਹਉਮੈ", e: "self-claim", refs: [["hukam", 2], ["hukam", 5]] },
    { g: "ਸਚੁ", e: "Truth, already so", refs: [["hukam", 2]] },
    { g: "ਗੁਰ ਪ੍ਰਸਾਦਿ", e: "received through Guru", refs: [["hukam", 2], ["hukam", 5]] },
    { g: "ਸੋਚੈ ਸੋਚਿ", e: "cleansing and cleanness", refs: [["hukam", 3]] },
    { g: "ਰਜਾਈ", e: "of the Will: two readings", refs: [["hukam", 3]] },
    { g: "ਲਿਖਿਆ ਨਾਲਿ", e: "written along with", refs: [["hukam", 3]] },
    { g: "ਭਵਾਈਅਹਿ", e: "are made to wander", refs: [["hukam", 4]] },
    { g: "ਜੋਰੁ", e: "power to command the result", refs: [["hukam", 5]] },
    { g: "ਨਦਰਿ", e: "the gracious glance", refs: [["hukam", 5]] },
    { g: "ਕਰਮੁ", e: "grace, in pauri 38", refs: [["hukam", 5]] }
  ],

  /* Questions a reading leaves open: candidates for later questions */
  threads: [
    { t: "The precise grammatical relation of ਰਜਾਈ and ਲਿਖਿਆ ਨਾਲਿ", from: ["hukam", 3] },
    { t: "The full relationship between ਕੂੜੈ ਪਾਲਿ and ਹਉਮੈ", from: ["hukam", 5] },
    { t: "How understanding, practice and grace unfold together", from: ["hukam", 5] },
    { t: "What the two pauris leave unsettled about freedom and determination", from: ["hukam", 4] }
  ]
};
