// Latest read wins: an answer is applied only if no later-issued read has been applied.

export function latestReads(load, apply, fail) {
  let issued = 0;
  let applied = 0;
  return {
    async read() {
      const sequence = ++issued;
      const result = await load();
      if (sequence <= applied) return;
      if (result.outcome === "ok" || result.status === 404 || result.status === 422) {
        applied = sequence;
        apply(result);
      } else {
        fail(result);
      }
    },
    // Ignore the answers of all reads issued so far, e.g. once a write has changed the data.
    discardPending() {
      applied = issued;
    },
  };
}
