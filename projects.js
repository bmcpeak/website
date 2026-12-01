// =============================================================================
// PROJECT CARDS — edit this file to add, remove, or change cards on the homepage.
//
// Each card is one { ... } block. Cards appear in the order listed here.
// Fields:
//   title   – card heading
//   summary – one or two sentences
//   link    – where clicking the card goes (a full https://... URL, or a file like "cv.pdf")
//   status  – small label, e.g. "2026", "in preparation", "ongoing"
//   image   – path to an image, e.g. "images/my-project.jpg".
//             Leave it as "" to show the plain placeholder.
//
// To add a card: copy one whole block (from { to },), paste it, and change the text.
// Keep the quotes around every value and a comma after each closing }.
// =============================================================================

const PROJECTS = [
  {
    title: "Wormholes and the imaginary distance bound",
    summary: "With Juan Maldacena and Alexander Maloney. We conjecture that axion wormhole effects limit how far a theory can be continued to imaginary values of its couplings, and that instantons destabilize all such wormholes in string theory.",
    link: "https://arxiv.org/abs/2605.05336",
    status: "arXiv · 2026",
    image: "images/wormhole.svg",
  },
  {
    title: "Transformer explainer",
    summary: "A walk-through of the basics of how language models work: tokens, embeddings, positional encoding, attention, KV cache, and next-token prediction.",
    link: "https://brianmcpeak.substack.com/p/transformer-explainer",
    status: "Substack · Nov 2026",
    image: "images/transformer-explainer.jpg",
  },
  {
    title: "Experiments in oversight gaming",
    summary: "When do LLMs solve problems honestly, and when do they exploit bugs in the grader?",
    link: "https://brianmcpeak.substack.com/p/experiments-in-oversight-gaming",
    status: "Substack · Oct 2026",
    image: "images/experiments-in-oversight-gaming.jpg",
  },
  {
    title: "Scaling laws for simple datasets",
    summary: "Can you see power-law loss scaling for image classification on MNIST and CIFAR-10?",
    link: "https://brianmcpeak.substack.com/p/scaling-laws-for-simple-datasets",
    status: "Substack · Feb 2026",
    image: "images/scaling-laws-for-simple-datasets.jpg",
  },
];
