import React from "react";
import { DocsThemeConfig } from "nextra-theme-docs";

const config: DocsThemeConfig = {
  logo: (
    <span style={{ fontWeight: 700, fontSize: 18 }}>
      Match India
    </span>
  ),
  project: {
    link: "https://github.com/mohdomar1/biohack-osu-2026",
  },
  docsRepositoryBase:
    "https://github.com/mohdomar1/biohack-osu-2026",
  footer: {
    content: (
      <span>
        Match India &mdash; Educational kidney allocation research
        {" | Adapted from "}
        <a
          href="https://github.com/KULDUDECS50/biohack-osu-2026"
          target="_blank"
          rel="noopener noreferrer"
        >
          BioHack OSU 2026 &mdash; Match
        </a>
      </span>
    ),
  },
  head: (
    <>
      <meta
        name="viewport"
        content="width=device-width, initial-scale=1.0"
      />
      <meta
        name="description"
        content="Match India is an educational kidney allocation research prototype using synthetic data. Adapted from the original BioHack OSU 2026 Match project. Not intended for clinical use."
      />
      <title>Match India - Kidney Allocation Research</title>
    </>
  ),
  sidebar: {
    defaultMenuCollapseLevel: 1,
    toggleButton: true
  },
  toc: {
    float: true
  }
};

export default config;
