import { useState } from "react";

const inputClass =
  "mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 text-sm shadow-sm " +
  "focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500";
const labelClass = "block text-sm font-medium text-gray-700";

/**
 * SkillsCard — editable list of skill tags.
 *
 * Controlled component: the parent (StudentProfileForm) owns the
 * `skills` array in its own state and passes it down along with
 * `onChange`, so it can be merged into the profile payload on submit
 * without needing react-hook-form's useFieldArray for plain strings.
 *
 * @param {{ skills: string[], onChange: (skills: string[]) => void }} props
 */
export default function SkillsCard({ skills = [], onChange }) {
  const [draft, setDraft] = useState("");

  const addSkill = () => {
    const value = draft.trim();
    if (!value) return;
    if (skills.some((s) => s.toLowerCase() === value.toLowerCase())) {
      setDraft("");
      return;
    }
    onChange([...skills, value]);
    setDraft("");
  };

  const removeSkill = (skillToRemove) => {
    onChange(skills.filter((s) => s !== skillToRemove));
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter" || e.key === ",") {
      e.preventDefault();
      addSkill();
    }
  };

  return (
    <section className="rounded-lg border border-gray-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-gray-900">Skills</h2>
      <p className="mt-1 text-sm text-gray-500">
        Add the skills you want recruiters to see on your profile.
      </p>

      <div className="mt-4">
        <label htmlFor="skill-input" className={labelClass}>
          Add a skill
        </label>
        <div className="mt-1 flex gap-2">
          <input
            id="skill-input"
            type="text"
            placeholder="e.g. React, Python, SQL"
            className={inputClass}
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={handleKeyDown}
          />
          <button
            type="button"
            onClick={addSkill}
            className="mt-1 shrink-0 rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium
                       text-white hover:bg-indigo-500 focus:outline-none focus:ring-2
                       focus:ring-indigo-500 focus:ring-offset-2"
          >
            Add
          </button>
        </div>
        <p className="mt-1 text-xs text-gray-400">Press Enter or comma to add a skill.</p>
      </div>

      <div className="mt-4 flex flex-wrap gap-2">
        {skills.length === 0 && (
          <p className="text-sm text-gray-400">No skills added yet.</p>
        )}
        {skills.map((skill) => (
          <span
            key={skill}
            className="inline-flex items-center gap-1 rounded-full bg-indigo-50 px-3 py-1
                       text-sm font-medium text-indigo-700"
          >
            {skill}
            <button
              type="button"
              onClick={() => removeSkill(skill)}
              aria-label={`Remove ${skill}`}
              className="ml-1 text-indigo-400 hover:text-indigo-700"
            >
              ×
            </button>
          </span>
        ))}
      </div>
    </section>
  );
}
