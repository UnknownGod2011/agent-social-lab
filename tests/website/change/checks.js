// QA's local check on a fresh page. The independent evaluator never reads it.
reserve("Ana");
reserve("Ben");
if (reserve(" ben ")) throw Error("Duplicate");
cancelSeat();
if (state.confirmed !== "Ben" || state.waiting.length) throw Error("Promotion");
