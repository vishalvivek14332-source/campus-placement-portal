import { useState } from "react";

import Card from "../ui/Card";
import Input from "../ui/Input";
import Button from "../ui/Button";
import Badge from "../ui/Badge";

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
    <Card title="Skills" subtitle="Add the skills you want recruiters to see on your profile.">
      <div className="flex items-end gap-2">
        <div className="flex-1">
          <Input
            id="skill-input"
            type="text"
            label="Add a skill"
            placeholder="e.g. React, Python, SQL"
            helperText="Press Enter or comma to add a skill."
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            onKeyDown={handleKeyDown}
          />
        </div>
        <Button type="button" onClick={addSkill}>
          Add
        </Button>
      </div>

      <div className="mt-4 flex flex-wrap gap-2">
        {skills.length === 0 && <p className="text-sm text-gray-400">No skills added yet.</p>}
        {skills.map((skill) => (
          <Badge key={skill} variant="info" className="gap-1">
            {skill}
            <button
              type="button"
              onClick={() => removeSkill(skill)}
              aria-label={`Remove ${skill}`}
              className="ml-1 text-indigo-400 hover:text-indigo-700"
            >
              ×
            </button>
          </Badge>
        ))}
      </div>
    </Card>
  );
}
