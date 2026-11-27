#ifndef URL_UTILS_H
#define URL_UTILS_H

#define MAX_URL_LENGTH 500

void normalize_url(
    const char *base_url,
    const char *link,
    char *result,
    int result_size
);

#endif