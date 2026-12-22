import { restore, type GameState } from './engine'
import type { Story } from '../model'

type DeviceStorage = {
  getItem(key: string): Promise<string | null>
  setItem(key: string, value: string): Promise<void>
  removeItem(key: string): Promise<void>
}

// Keep the original key for compatibility. Progress belongs to the stable
// story ID, independent of its display order, title or future store SKU.
const keyOf = (id: string) => 'still-logged-in/v1/' + id
const spareOf = (id: string) => 'still-logged-in/backup/v1/' + id

export function createSaveStore(storage: DeviceStorage, keepBackup: boolean) {
  let writes = Promise.resolve()
  return {
    async read(story: Story) {
      await writes
      const raw = await storage.getItem(keyOf(story.id))
      const primary = restore(story, raw)
      if (!keepBackup || primary.started) return primary
      return restore(story, await storage.getItem(spareOf(story.id)))
    },
    write(id: string, state: GameState) {
      // Serialize across remounts so a delayed pin cannot undo a restart.
      const result = writes.then(async () => {
        if (!state.started) {
          // Never resurrect an erased story from its spare.
          if (keepBackup) await storage.removeItem(spareOf(id))
          await storage.removeItem(keyOf(id))
          return
        }
        const value = JSON.stringify(state)
        await storage.setItem(keyOf(id), value)
        if (keepBackup) await storage.setItem(spareOf(id), value)
      })
      // Each caller sees its own error. A temporary write failure must not
      // block all future writes or prevent the next story loading.
      writes = result.catch(() => {})
      return result
    },
  }
}
