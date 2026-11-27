#ifndef LINK_PARSER_H
#define LINK_PARSER_H

#define MAX_LINKS 100
#define MAX_URL_LENGTH 500

int extract_links(
    const char *html_file,
    char links[][MAX_URL_LENGTH]
);

#endif