export function fetchOriginalPdf(
  fileId: string,
  token: string,
  signal?: AbortSignal,
): Promise<Response> {
  return fetch(
    "/api/v1/paper-files/" + encodeURIComponent(fileId) + "/content",
    {
      headers: { Authorization: "Bearer " + token },
      ...(signal && { signal }),
    },
  );
}
