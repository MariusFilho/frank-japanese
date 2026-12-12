// Explains the particles a story token carries after its dictionary form, as in 菖蒲と = 菖蒲 + と.

const PARTICLES = {
  は: { en: 'topic', pt: 'tópico' },
  が: { en: 'subject', pt: 'sujeito' },
  を: { en: 'object', pt: 'objeto' },
  に: { en: 'to, at, in', pt: 'para, em' },
  へ: { en: 'toward', pt: 'em direção a' },
  と: { en: 'and, with; quotes', pt: 'e, com; cita uma fala' },
  で: { en: 'at, by, with', pt: 'em, com, por' },
  の: { en: "'s, of", pt: 'de' },
  も: { en: 'also, too', pt: 'também' },
  から: { en: 'from', pt: 'de, desde' },
  まで: { en: 'until, as far as', pt: 'até' },
  より: { en: 'than', pt: 'do que' },
  や: { en: 'and (among others)', pt: 'e (entre outros)' },
};

// Longest first, so から is read as one particle rather than failing on か.
const LONGEST_FIRST = Object.keys(PARTICLES).sort((a, b) => b.length - a.length);

// Verbs and adjectives can end in と or で for other reasons (行くと, 来て),
// so only nouns, pronouns and names get a breakdown.
const INFLECTING_ENDING = /[うくぐすつぬぶむるい]$/;

export function particleBreakdown(surface, word, language) {
  if (!surface || !word || surface === word || !surface.startsWith(word) || INFLECTING_ENDING.test(word)) {
    return [];
  }
  const found = [];
  let rest = surface.slice(word.length);
  while (rest) {
    const particle = LONGEST_FIRST.find(candidate => rest.startsWith(candidate));
    if (!particle) return [];
    found.push({ particle, meaning: PARTICLES[particle][language === 'pt' ? 'pt' : 'en'] });
    rest = rest.slice(particle.length);
  }
  return found;
}
