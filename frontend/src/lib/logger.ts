// Simple client-side logger with level gating
// Use: logger.info('message', { meta })

export type LogMeta = Record<string, any>

class Logger {
  constructor(private prefix = 'app') {}

  info(msg: string, meta?: LogMeta) {
    // eslint-disable-next-line no-console
    console.info(`[${this.prefix}] ${msg}`, meta ?? {})
  }
  warn(msg: string, meta?: LogMeta) {
    // eslint-disable-next-line no-console
    console.warn(`[${this.prefix}] ${msg}`, meta ?? {})
  }
  error(msg: string, meta?: LogMeta) {
    // eslint-disable-next-line no-console
    console.error(`[${this.prefix}] ${msg}`, meta ?? {})
  }
}

const logger = new Logger('frontend')
export default logger
