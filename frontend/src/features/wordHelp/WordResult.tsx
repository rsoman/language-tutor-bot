import type { Word } from '../../api/client'
import styles from './WordHelp.module.css'

type WordResultProps = {
  word: Word
  languageCode: string
  /** False when the word would push the message past its limit. */
  fits: boolean
  onInsert: (headword: string) => void
}

/** The found word, its features (D0003) and an example sentence. */
export function WordResult({ word, languageCode, fits, onInsert }: WordResultProps) {
  const featureLine = [
    word.part_of_speech,
    ...word.features.map((feature) => `${feature.name}: ${feature.value}`),
  ].join(' · ')
  const example = word.example

  return (
    <>
      <div className={styles.result}>
        <p className={styles.headword} lang={languageCode}>
          {word.headword}
        </p>
        <p className={styles.features}>{featureLine}</p>
        {example && (
          <>
            <p className={styles.example} lang={languageCode}>
              {example.text}
            </p>
            {example.translation && <p className={styles.features}>{example.translation}</p>}
          </>
        )}
      </div>
      {!fits && <p className={styles.message}>Your message is too long to add this word.</p>}
      <button
        type="button"
        className={styles.insert}
        disabled={!fits}
        onClick={() => onInsert(word.headword)}
      >
        Insert into my message
      </button>
    </>
  )
}
