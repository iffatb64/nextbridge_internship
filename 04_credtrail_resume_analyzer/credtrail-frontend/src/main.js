import "./style.css";
import {
  analyzeResumeJob,
  checkBackendHealth,
  startResumeJob,
  getResumeJobStatus,
} from "./api.js";

const form = document.querySelector("#analysis-form");
const fileInput = document.querySelector("#resume-file");
const selectedFile = document.querySelector("#selected-file");
const jobDescription = document.querySelector("#job-description");
const characterCount = document.querySelector("#character-count");
const analyzeButton = document.querySelector("#analyze-button");
const loading = document.querySelector("#loading");
const errorMessage = document.querySelector("#error-message");
const results = document.querySelector("#results");
const backendStatus = document.querySelector("#backend-status");
const progressPanel = document.createElement("div");
progressPanel.id = "progress-panel";
progressPanel.hidden = true;
document.querySelector(".panel").appendChild(progressPanel);

const escapeHtml = (value) =>
  String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");

function showError(message) {
  errorMessage.textContent = message;
  errorMessage.hidden = false;
}

function setLoading(isLoading) {
  loading.hidden = !isLoading;
  analyzeButton.disabled = isLoading;
  analyzeButton.textContent = isLoading
    ? "Analyzing..."
    : "Analyze Resume";
}

function renderProgress(status) {
  const stages = [
    "Resume uploaded",
    "Text extracted",
    "Parsing resume information...",
    "Parsing job description",
    "Comparing skills and requirements",
    "Preparing final analysis",
  ];

  const html = `
    <div class="progress-header">
      <strong>Analysis progress</strong>
      <span class="elapsed">Elapsed: ${Math.max(0, status.elapsed_seconds)}s</span>
    </div>
    <ol class="progress-list" aria-live="polite">
      ${stages
        .map((label) => {
          const isActive = label === status.current_stage;
          const isCompleted = stages.indexOf(label) < stages.indexOf(status.current_stage) || status.status === "completed";
          return `
            <li class="progress-item ${isCompleted ? "completed" : isActive ? "active" : "pending"}">
              <span class="label">${label}</span>
              ${isCompleted ? '<span class="check">✓</span>' : isActive ? '<span class="dot">●</span>' : '<span class="circle">○</span>'}
            </li>
          `;
        })
        .join("")}
    </ol>
    <div class="progress-bar">
      <div class="progress-fill" style="width: ${status.progress_percentage}%" aria-valuenow="${status.progress_percentage}" aria-valuemin="0" aria-valuemax="100"></div>
    </div>
  `;

  progressPanel.innerHTML = html;
  progressPanel.hidden = false;
}

function renderTags(items, emptyMessage = "None found") {
  if (!Array.isArray(items) || items.length === 0) {
    return `<p class="muted">${escapeHtml(emptyMessage)}</p>`;
  }

  return `
    <div class="tags">
      ${items
        .map((item) => `<span>${escapeHtml(item)}</span>`)
        .join("")}
    </div>
  `;
}

function renderTextList(items, emptyMessage = "None found") {
  if (!Array.isArray(items) || items.length === 0) {
    return `<p class="muted">${escapeHtml(emptyMessage)}</p>`;
  }

  return `
    <ul>
      ${items
        .map((item) => `<li>${escapeHtml(item)}</li>`)
        .join("")}
    </ul>
  `;
}

function uniqueNonEmpty(items = []) {
  return Array.from(
    new Set(
      items
        .filter((item) => item || item === 0)
        .map((item) => String(item).trim())
        .filter(Boolean)
    )
  );
}

function scoreLabel(score) {
  if (score >= 80) return "Excellent";
  if (score >= 65) return "Good";
  if (score >= 50) return "Moderate";
  return "Needs Improvement";
}

function scoreRingMarkup(score) {
  const percentage = Number(score || 0).toFixed(1);
  const label = scoreLabel(score);
  const filled = Math.min(Math.max(Number(score || 0), 0), 100);
  const accent =
    filled >= 80
      ? "#16a34a"
      : filled >= 65
      ? "#0f766e"
      : filled >= 50
      ? "#d97706"
      : "#b91c1c";

  return `
    <div class="score-ring" style="--score:${filled}; --score-color:${accent};" aria-label="Overall score ${percentage}%, ${label}">
      <div class="score-ring__inner">
        <strong>${percentage}%</strong>
        <span>${label}</span>
      </div>
    </div>
  `;
}

function renderContactInfo(contact) {
  const fields = [
    ["Name", contact.name],
    ["Email", contact.email],
    ["Phone", contact.phone],
    ["Location", contact.location],
    ["LinkedIn", contact.linkedin],
    ["GitHub", contact.github],
    ["Portfolio", contact.portfolio],
  ].filter(([, value]) => value && String(value).trim());

  if (!fields.length) {
    return `<p class="muted">No contact information extracted.</p>`;
  }

  return `
    <div class="contact-grid">
      ${fields
        .map(
          ([label, value]) => `
            <p>
              <span>${escapeHtml(label)}</span>
              ${escapeHtml(value)}
            </p>
          `
        )
        .join("")}
    </div>
  `;
}

function renderSection(title, content) {
  return `
    <div class="resume-section">
      <div class="resume-section-header">
        <h4>${escapeHtml(title)}</h4>
      </div>
      ${content}
    </div>
  `;
}

function renderRequirements(items) {
  if (!Array.isArray(items) || items.length === 0) {
    return `<p class="muted">No requirements in this category.</p>`;
  }

  return items
    .map((item) => {
      const similarity = Number(item.similarity_score ?? 0) * 100;

      return `
        <div class="requirement-item">
          <strong>${escapeHtml(item.job_requirement)}</strong>
          <span>${similarity.toFixed(1)}% similarity</span>
          <p>${escapeHtml(item.explanation)}</p>
        </div>
      `;
    })
    .join("");
}

function renderFeedbackStrengths(items) {
  if (!Array.isArray(items) || items.length === 0) {
    return `<p class="muted">No strengths were identified yet.</p>`;
  }
  return items
    .map((item) => {
      // Normalize evidence array safely. Backend uses `resume_evidence`,
      // but accept alternative `resumeEvidence` just in case.
      const evidence = Array.isArray(item?.resume_evidence)
        ? item.resume_evidence
        : Array.isArray(item?.resumeEvidence)
        ? item.resumeEvidence
        : [];

      const evidenceHtml = evidence.length
        ? evidence.map((ev) => `<span>${escapeHtml(ev)}</span>`).join("")
        : "<p class=\"muted\">No evidence provided.</p>";

      return `
        <article class="feedback-chip feedback-strong">
          <strong>${escapeHtml(item?.requirement || "Requirement")}</strong>
          <p>${escapeHtml(item?.message || "Supporting evidence found.")}</p>
          <div class="evidence">
            ${evidenceHtml}
          </div>
        </article>
      `;
    })
    .join("");
}

function renderFeedbackImprovements(items) {
  if (!Array.isArray(items) || items.length === 0) {
    return `<p class="muted">No improvement recommendations available.</p>`;
  }

  return items
    .map((item) => `
      <article class="feedback-row feedback-improve">
        <div>
          <strong>${escapeHtml(item.area)}</strong>
          <p>${escapeHtml(item.suggestion)}</p>
        </div>
        <span class="priority ${escapeHtml(item.priority)}">
          ${escapeHtml(item.priority)}
        </span>
      </article>
    `)
    .join("");
}

// Normalization helpers
function uniqueByNormalizedText(items = [], getter = (x) => x) {
  const seen = new Set();
  const out = [];
  for (const it of items || []) {
    try {
      const text = String(getter(it) || "").trim().toLowerCase();
      if (!text) continue;
      if (!seen.has(text)) {
        seen.add(text);
        out.push(it);
      }
    } catch (e) {
      continue;
    }
  }
  return out;
}

function normalizeStrengths(data) {
  const fb = data?.feedback?.strengths;
  if (Array.isArray(fb) && fb.length > 0) {
    // validate entries have a requirement
    const valid = fb.filter((s) => s && (s.requirement || s.requirement === 0));
    if (valid.length) return uniqueByNormalizedText(valid, (x) => x.requirement);
  }

  // Fallback: derive from match_result.matched_requirements
  const sourced = (data?.match_result?.matched_requirements || [])
    .map((item) => ({
      requirement: item.job_requirement,
      resume_evidence: Array.isArray(item.matched_resume_content)
        ? item.matched_resume_content
        : [],
      message: item.explanation || "",
    }))
    .filter((it) => it.requirement && String(it.requirement).trim());

  return uniqueByNormalizedText(sourced, (x) => x.requirement);
}

function normalizeImprovements(data) {
  const fb = data?.feedback?.improvements;
  if (Array.isArray(fb) && fb.length > 0) {
    const valid = fb.filter((i) => i && (i.area || i.area === 0));
    if (valid.length) return uniqueByNormalizedText(valid, (x) => x.area);
  }

  const partial = (data?.match_result?.partially_matched_requirements || []).map((item) => ({
    area: item.job_requirement,
    suggestion: item.explanation || "",
    priority: "medium",
  }));

  const missing = (data?.match_result?.missing_requirements || []).map((item) => ({
    area: item.job_requirement,
    suggestion: item.explanation || "",
    priority: "high",
  }));

  const combined = [...partial, ...missing].filter((it) => it.area && String(it.area).trim());
  return uniqueByNormalizedText(combined, (x) => x.area);
}

function normalizeKeywordGaps(data) {
  const fb = data?.feedback?.keyword_gaps;
  if (Array.isArray(fb) && fb.length > 0) {
    const valid = fb.filter((k) => k && (k.keyword || k.keyword === 0));
    if (valid.length) return uniqueByNormalizedText(valid, (x) => x.keyword);
  }

  const missing = data?.match_result?.missing_requirements || [];
  const required = (data?.parsed_job?.required_skills || []).map((s) => String(s).trim());
  const preferred = (data?.parsed_job?.preferred_skills || []).map((s) => String(s).trim());

  const gaps = [];
  for (const item of missing) {
    const req = String(item.job_requirement || "").trim();
    if (!req) continue;
    const lower = req.toLowerCase();
    const foundRequired = required.find((r) => r.toLowerCase() === lower);
    if (foundRequired) {
      gaps.push({ keyword: foundRequired, importance: "required" });
      continue;
    }
    const foundPreferred = preferred.find((r) => r.toLowerCase() === lower);
    if (foundPreferred) {
      gaps.push({ keyword: foundPreferred, importance: "preferred" });
    }
  }

  return uniqueByNormalizedText(gaps, (x) => x.keyword);
}

function renderFeedbackKeywordGaps(items) {
  if (!Array.isArray(items) || items.length === 0) {
    return `<p class="muted">No keyword gaps identified.</p>`;
  }

  return items
    .map((item) => `
      <span class="keyword-gap ${
        item.importance === "required" ? "required" : "preferred"
      }">
        ${escapeHtml(item.keyword)}
      </span>
    `)
    .join("");
}

function renderEducation(items) {
  if (!Array.isArray(items) || items.length === 0) {
    return `<p class="muted">No education extracted.</p>`;
  }

  return items
    .map((item) => {
      const date =
        item.graduation_date ||
        [item.start_date, item.end_date].filter(Boolean).join(" – ");

      return `
        <div class="entry">
          <strong>${escapeHtml(item.degree || "Qualification")}</strong>
          <p>${escapeHtml(item.institution || "Institution not provided")}</p>
          ${date ? `<small>${escapeHtml(date)}</small>` : ""}
        </div>
      `;
    })
    .join("");
}

function renderProjects(items) {
  if (!Array.isArray(items) || items.length === 0) {
    return `<p class="muted">No projects extracted.</p>`;
  }

  return items
    .map((item) => {
      const description = item.description || item.summary;

      return `
        <div class="entry">
          <strong>${escapeHtml(item.name || "Unnamed project")}</strong>
          ${description ? `<p>${escapeHtml(description)}</p>` : ""}
          ${renderTextList(item.details, "")}
          ${renderTags(item.technologies, "No technologies extracted")}
        </div>
      `;
    })
    .join("");
}

function renderExperience(items) {
  if (!Array.isArray(items) || items.length === 0) {
    return `<p class="muted">No employment experience extracted.</p>`;
  }

  return items
    .map((item) => {
      const date = [item.start_date, item.end_date]
        .filter(Boolean)
        .join(" – ");

      return `
        <div class="entry">
          <strong>${escapeHtml(item.job_title || "Role not provided")}</strong>
          <p>${escapeHtml(item.company || "Company not provided")}</p>
          ${date ? `<small>${escapeHtml(date)}</small>` : ""}
          ${renderTextList(item.responsibilities)}
        </div>
      `;
    })
    .join("");
}

function renderResume(resume) {
  const contact = resume.contact_information || {};

  document.querySelector("#resume-details").innerHTML = `
    <div class="subsection">
      <h3>Contact information</h3>
      <div class="contact-grid">
        <p><span>Name</span>${escapeHtml(contact.name || "Not found")}</p>
        <p><span>Email</span>${escapeHtml(contact.email || "Not found")}</p>
        <p><span>Phone</span>${escapeHtml(contact.phone || "Not found")}</p>
        <p><span>Location</span>${escapeHtml(contact.location || "Not found")}</p>
        <p><span>LinkedIn</span>${escapeHtml(contact.linkedin || "Not found")}</p>
        <p><span>GitHub</span>${escapeHtml(contact.github || "Not found")}</p>
      </div>
    </div>

    <div class="subsection">
      <h3>Professional summary</h3>
      <p>${escapeHtml(resume.professional_summary || "No summary extracted.")}</p>
    </div>

    <div class="subsection">
      <h3>Technical skills</h3>
      ${renderTags(resume.technical_skills)}
    </div>

    <div class="subsection">
      <h3>Soft skills</h3>
      ${renderTags(resume.soft_skills)}
    </div>

    <div class="subsection">
      <h3>Experience</h3>
      ${renderExperience(resume.experience)}
    </div>

    <div class="subsection">
      <h3>Projects</h3>
      ${renderProjects(resume.projects)}
    </div>

    <div class="subsection">
      <h3>Education</h3>
      ${renderEducation(resume.education)}
    </div>

    <div class="subsection">
      <h3>Certifications</h3>
      ${renderTextList(resume.certifications)}
    </div>
  `;
}

function renderJob(job) {
  document.querySelector("#job-details").innerHTML = `
    <div class="subsection">
      <h3>Job title</h3>
      <p>${escapeHtml(job.job_title || "Not identified")}</p>
    </div>

    <div class="subsection">
      <h3>Required skills</h3>
      ${renderTags(job.required_skills)}
    </div>

    <div class="subsection">
      <h3>Preferred skills</h3>
      ${renderTags(job.preferred_skills)}
    </div>

    <div class="subsection">
      <h3>Responsibilities</h3>
      ${renderTextList(job.responsibilities)}
    </div>

    <div class="subsection">
      <h3>Experience requirements</h3>
      ${renderTextList(job.experience_requirements)}
    </div>

    <div class="subsection">
      <h3>Education requirements</h3>
      ${renderTextList(job.education_requirements)}
    </div>

    <div class="subsection">
      <h3>Technical keywords</h3>
      ${renderTags(job.technical_keywords)}
    </div>
  `;
}

function renderResults(data) {
  const match = data.match_result || {};
  const overallScore = Number(match.overall_match_score || 0);
  try {
    // Populate detailed requirement buckets (kept inside collapsed details)
    document.querySelector("#matched-requirements").innerHTML =
      renderRequirements(match.matched_requirements);

    document.querySelector("#partial-requirements").innerHTML =
      renderRequirements(match.partially_matched_requirements);

    document.querySelector("#missing-requirements").innerHTML =
      renderRequirements(match.missing_requirements);

    // Normalize structured feedback with fallbacks from match_result
    const strengths = normalizeStrengths(data);
    const improvements = normalizeImprovements(data);
    const keywordGaps = normalizeKeywordGaps(data);

    // Render the primary feedback panel (single overall score ring)
    document.querySelector("#feedback-overall-score").innerHTML =
      scoreRingMarkup(overallScore);

    // Render normalized feedback lists
    document.querySelector("#feedback-strengths").innerHTML =
      renderFeedbackStrengths(strengths);
    document.querySelector("#feedback-improvements").innerHTML =
      renderFeedbackImprovements(improvements);
    document.querySelector("#feedback-keyword-gaps").innerHTML =
      renderFeedbackKeywordGaps(keywordGaps);

    // Render parsed resume into left column
    renderResume(data.parsed_resume || {});

    // Hide progress and reveal results
    progressPanel.hidden = true;
    results.hidden = false;
    results.scrollIntoView({ behavior: "smooth" });
  } catch (err) {
    // If rendering fails, hide progress, surface safe error, and log original error
    progressPanel.hidden = true;
    results.hidden = true;
    errorMessage.textContent =
      "An error occurred while rendering results. Please try again.";
    errorMessage.hidden = false;
    console.error("renderResults error:", err);
  }
}

fileInput.addEventListener("change", () => {
  const file = fileInput.files[0];

  selectedFile.textContent = file
    ? `${file.name} · ${(file.size / 1024 / 1024).toFixed(2)} MB`
    : "No file selected";
});

jobDescription.addEventListener("input", () => {
  characterCount.textContent =
    `${jobDescription.value.length} characters`;
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();

  errorMessage.hidden = true;
  results.hidden = true;

  const file = fileInput.files[0];
  const description = jobDescription.value.trim();

  if (!file) {
    showError("Please select a PDF or DOCX resume.");
    return;
  }

  const extension = file.name.split(".").pop()?.toLowerCase();

  if (!["pdf", "docx"].includes(extension)) {
    showError("Only PDF and DOCX files are supported.");
    return;
  }

  if (description.length < 30) {
    showError("The job description must contain at least 30 characters.");
    return;
  }

  try {
    setLoading(true);
    errorMessage.hidden = true;
    // Start job and poll status
    const { job_id: jobId } = await startResumeJob(file, description);

    let stopped = false;
    async function poll() {
      try {
        const status = await getResumeJobStatus(jobId);
        renderProgress(status);
        if (status.status === "completed") {
          stopped = true;
          renderResults(status.result);
          setLoading(false);
        } else if (status.status === "failed") {
          stopped = true;
          showError(status.error || "Analysis failed.");
          setLoading(false);
        }
      } catch (err) {
        // network or 404 — stop polling on not found or other client errors
        stopped = true;
        showError(err.message || "Analysis failed.");
        setLoading(false);
      }
      if (!stopped) setTimeout(poll, 1000);
    }

    poll();
  } catch (error) {
    showError(error.message || "Analysis failed.");
    setLoading(false);
  }
});

async function initialize() {
  try {
    await checkBackendHealth();

    backendStatus.textContent = "Backend connected";
    backendStatus.className = "status status-online";
  } catch {
    backendStatus.textContent = "Backend offline";
    backendStatus.className = "status status-offline";
  }
}

initialize();