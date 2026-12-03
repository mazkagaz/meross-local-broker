/**
 * Browser downloads through a short-lived anchor.
 *
 * Android WebView dispatches its download listener asynchronously. Revoking
 * the blob immediately after the click lets the listener read an invalid URL
 * and silently drops the download. Keep the URL alive for the same 10-second
 * window used by Home Assistant's own file_download utility.
 */
export const BLOB_REVOKE_DELAY_MS = 10_000;

export function saveBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  anchor.style.display = 'none';
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), BLOB_REVOKE_DELAY_MS);
}
