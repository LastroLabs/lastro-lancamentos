import { copy } from "../copy";

/**
 * Name of a person of the firm, marked when it is the signed-in one. `GET /session` has no member
 * id, so the comparison is by username (unique and stored in lower case).
 */
export function personName(person: { name: string; username: string }, currentUsername: string | undefined): string {
  return person.username === currentUsername ? `${person.name} ${copy.manager.you}` : person.name;
}
