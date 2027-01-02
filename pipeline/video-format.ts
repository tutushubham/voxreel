/** Frame rate and frame size shared by every render stage and the quality gate. */
export const FPS = Number(process.env.REEL_FPS ?? 60);

export function frameSize(format?: string): { width: number; height: number } {
  return format === "youtube-longform"
    ? { width: 1920, height: 1080 }
    : { width: 1080, height: 1920 };
}
