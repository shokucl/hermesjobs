// ATS-friendly single-page resume template for Typst (supports EN & ES)
// Uses Libertinus Serif (bundled with Typst — zero external font dependencies)

#set page(paper: "us-letter", margin: (x: 0.55in, y: 0.5in))
#set text(font: "Libertinus Serif", size: 10pt, lang: "en")
#set par(leading: 0.55em, justify: false)
#set list(indent: 0.8em, body-indent: 0.4em, spacing: 0.35em)

#let sec(title) = {
  v(0.55em)
  text(size: 10.5pt, weight: "bold", upper(title))
  v(-0.55em)
  line(length: 100%, stroke: 0.6pt)
  v(0.15em)
}

#let item(l, r, sub: "", sr: "") = {
  grid(columns: (1fr, auto), strong(l), r)
  if sub != "" or sr != "" {
    v(-0.4em)
    grid(columns: (1fr, auto), emph(sub), emph(sr))
  }
  v(0.15em)
}

#align(center)[
  #text(size: 18pt, weight: "bold")[YOUR FULL NAME]
  #v(-0.4em)
  #text(size: 9.5pt)[
    City, Country | +1 555-0100 | you\@example.com | linkedin.com/in/yourhandle | github.com/yourhandle
  ]
]

#sec("Summary")
2 to 3 lines tailored to the target role, highlighting core domain expertise,
quantifiable outcomes, and relevant tools from your master CV.

#sec("Experience")
#item("Role Title", "Jan 2025 - Present", sub: "Company Name", sr: "City / Remote")
- Concrete achievement with measurable impact and the specific tools or methods used.
- Standardized an operational or engineering workflow, improving traceability and reliability.

#sec("Projects")
#item("Featured Project", "Stack: Python, Docker, SQL")
- Problem solved, architecture choices, and verifiable result.

#sec("Technical Skills & Languages")
*Automation & Data:* Python, SQL, Excel | *Domain:* QA/QC, RCA, Process Control | *Languages:* English, Spanish

#sec("Education")
#item("Degree / Program", "2024", sub: "University / Institution", sr: "City")
