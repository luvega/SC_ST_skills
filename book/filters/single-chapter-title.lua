-- Quarto Book creates the canonical title from YAML. The marked source H1
-- remains in body-only drafts for editing, but must not increment the chapter
-- counter or appear as a second title in HTML/PDF. No scientific code runs.
function Header(header)
  if header.level == 1 and header.classes:includes("scst-body-title") then
    return {}
  end
end
