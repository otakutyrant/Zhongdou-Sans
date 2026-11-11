/** Keep maintained Markdown readable without assigning formatting ownership to other languages. */

const prettierConfig = {
  overrides: [
    { files: "*.md", options: { printWidth: 80, proseWrap: "always" } },
  ],
};

/** Resolve the shared Markdown formatting policy from the repository root. */
export default prettierConfig;
