# Reviewing content changes

Each directory in [packs](packs/) represents a book in [sources.json](sources.json).
Its collection files contain the entries that ship. The builder sets the
system version, formats source labels and adds structured attack damage.
It combines and sorts the collections without removing entries or text.

1. Review the source, citation, license, wording and required references
   before adding or restoring an entry. Keep raw imports, source extracts,
   discarded text, private audit notes and converter caches outside the
   public repository, including tests and intermediate commits.
2. Submit only the reviewed changes. Preserve stable IDs and slugs. Check
   repeated editor and display fields, prerequisites and links. Update
   the book's `source.json` and [summary.json](summary.json) for count changes.
3. Review each changed file in the diff. From the repository root, use
   `shasum -a 256 <path>` or `sha256sum <path>` and update only its entry
   in [reviewed-content.json](../reviewed-content.json). Add or remove paths
   for reviewed file additions or deletions. The inventory covers the full
   compendium, Operations Center pages and groups, GM tools and license notices.
4. Run the [build and checks](../README.md#building) and review the source
   and installer together. A checksum change records a review decision.
   Do not refresh the inventory just to clear a failing check.

The full import pipeline and original records stay in the separate audit
workspace. Building the module from this repository requires neither.
