function Section({ id, title, show, children }) {
  if (!show) return null;
  return (
    <section id={id} className="scroll-mt-20 border-t border-slate-200 py-12">
      <h2 className="mb-6 text-2xl font-bold tracking-tight text-slate-900">{title}</h2>
      {children}
    </section>
  );
}

const join = (...parts) => parts.filter(Boolean).join(" · ");

function Bullets({ items }) {
  if (!items?.length) return null;
  return (
    <ul className="list-disc space-y-1.5 pl-5 text-slate-600">
      {items.map((t, i) => (
        <li key={i}>{t}</li>
      ))}
    </ul>
  );
}

function getInitials(name) {
  if (!name) return "";
  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");
}

export default function Portfolio({ profile: p, onReset }) {
  const c = p.contact || {};
  const skills = (p.skills || []).filter((g) => g.items?.length);
  const experience = p.experience || [];
  const projects = p.projects || [];
  const education = p.education || [];
  const certifications = p.certifications || [];
  const achievements = p.achievements || [];
  const links = c.links || [];
  const hasContact = Boolean(c.email || c.phone || c.location || links.length);

  const nav = [
    ["about", "About", Boolean(p.about)],
    ["skills", "Skills", skills.length > 0],
    ["experience", "Experience", experience.length > 0],
    ["projects", "Projects", projects.length > 0],
    ["education", "Education", education.length > 0],
    ["contact", "Contact", hasContact],
  ].filter(([, , show]) => show);

  const initials = getInitials(p.name);

  return (
    <div className="min-h-screen bg-white text-slate-900">
      <header className="sticky top-0 z-10 border-b border-slate-200 bg-white/90 backdrop-blur">
        <nav className="mx-auto flex max-w-4xl flex-wrap items-center gap-4 p-4 text-sm">
          <strong className="mr-auto text-base font-bold tracking-tight text-slate-900">
            {p.name}
          </strong>
          {nav.map(([id, label]) => (
            <a
              key={id}
              href={`#${id}`}
              className="font-medium text-slate-600 transition-colors hover:text-indigo-600 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 rounded"
            >
              {label}
            </a>
          ))}
          <button
            type="button"
            onClick={onReset}
            className="cursor-pointer rounded-lg bg-indigo-600 px-3 py-1.5 font-medium text-white transition-colors hover:bg-indigo-700 focus:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-offset-2"
          >
            New resume
          </button>
        </nav>
      </header>

      <main className="mx-auto max-w-4xl px-4 break-words">
        <div className="py-16 md:py-24">
          <div className="flex flex-wrap items-center gap-5">
            {initials && (
              <div
                aria-hidden="true"
                className="flex size-16 shrink-0 items-center justify-center rounded-2xl bg-indigo-600 text-xl font-bold text-white shadow-sm md:size-20 md:text-2xl"
              >
                {initials}
              </div>
            )}
            <div>
              <p className="font-medium text-indigo-600">Hello, I’m</p>
              <h1 className="mt-1 text-4xl font-extrabold tracking-tight text-slate-900 md:text-6xl">
                {p.name}
              </h1>
            </div>
          </div>
          {p.headline && (
            <p className="mt-4 max-w-2xl text-xl text-slate-600">{p.headline}</p>
          )}
        </div>

        <Section id="about" title="About Me" show={Boolean(p.about)}>
          <p className="max-w-3xl leading-relaxed text-slate-600">{p.about}</p>
        </Section>

        <Section id="skills" title="Skills" show={skills.length > 0}>
          <div className="space-y-5">
            {skills.map((g, i) => (
              <div key={i}>
                <h3 className="mb-2 font-semibold text-slate-900">{g.category}</h3>
                <div className="flex flex-wrap gap-2">
                  {g.items.map((s, j) => (
                    <span
                      key={j}
                      className="rounded-full bg-indigo-50 px-3 py-1 text-sm font-medium text-indigo-700"
                    >
                      {s}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </Section>

        <Section id="experience" title="Experience" show={experience.length > 0}>
          <div className="space-y-6">
            {experience.map((x, i) => (
              <article key={i} className="border-l-2 border-indigo-200 pl-4">
                <h3 className="text-lg font-semibold text-slate-900">{x.role}</h3>
                {(x.company || x.duration) && (
                  <p className="mb-2 text-sm text-slate-500">
                    {join(x.company, x.duration)}
                  </p>
                )}
                <Bullets items={x.highlights} />
              </article>
            ))}
          </div>
        </Section>

        <Section id="projects" title="Projects" show={projects.length > 0}>
          <div className="grid gap-4 md:grid-cols-2">
            {projects.map((x, i) => (
              <article
                key={i}
                className="flex flex-col rounded-xl border border-slate-200 p-5 transition-colors hover:border-indigo-200"
              >
                <h3 className="text-lg font-semibold text-slate-900">{x.name}</h3>
                {x.description && (
                  <p className="mt-2 flex-1 text-slate-600">{x.description}</p>
                )}
                {x.tech?.length > 0 && (
                  <p className="mt-3 text-sm font-medium text-indigo-700">
                    {x.tech.join(" · ")}
                  </p>
                )}
                {x.url && (
                  <a
                    href={x.url}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-3 inline-block text-sm font-medium text-indigo-600 underline hover:text-indigo-800"
                  >
                    View project
                  </a>
                )}
              </article>
            ))}
          </div>
        </Section>

        <Section id="education" title="Education" show={education.length > 0}>
          <div className="space-y-4">
            {education.map((x, i) => (
              <article key={i}>
                <h3 className="font-semibold text-slate-900">{x.institution}</h3>
                {(x.degree || x.duration || x.score) && (
                  <p className="text-slate-600">
                    {join(x.degree, x.duration, x.score)}
                  </p>
                )}
              </article>
            ))}
          </div>
        </Section>

        <Section id="certifications" title="Certifications" show={certifications.length > 0}>
          <Bullets items={certifications} />
        </Section>

        <Section id="achievements" title="Achievements" show={achievements.length > 0}>
          <Bullets items={achievements} />
        </Section>

        <Section id="contact" title="Contact" show={hasContact}>
          <ul className="space-y-2 text-slate-700">
            {c.email && (
              <li>
                <a className="underline hover:text-indigo-600" href={`mailto:${c.email}`}>
                  {c.email}
                </a>
              </li>
            )}
            {c.phone && <li>{c.phone}</li>}
            {c.location && <li>{c.location}</li>}
            {links.map((l, i) => (
              <li key={i}>
                <a
                  className="underline hover:text-indigo-600"
                  href={l.url}
                  target="_blank"
                  rel="noreferrer"
                >
                  {l.label}
                </a>
              </li>
            ))}
          </ul>
        </Section>
      </main>
    </div>
  );
}
