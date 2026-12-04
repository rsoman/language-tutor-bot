import styles from './authForm.module.css'

type FormErrorProps = {
  message: string | null
}

/** The form's one error area. role="alert" so screen readers announce it when it appears. */
export function FormError({ message }: FormErrorProps) {
  return (
    <p role="alert" className={message ? styles.error : styles.errorEmpty}>
      {message}
    </p>
  )
}
