#ifndef WEB_PAGE_H
#define WEB_PAGE_H

#define MAX_URL_LENGTH 500
#define MAX_TITLE_LENGTH 200
#define MAX_PAGES 100

typedef struct
{
    char url[MAX_URL_LENGTH];
    char title[MAX_TITLE_LENGTH];
    char text_file[200];

} WebPage;


void save_web_page(
    const char *url,
    const char *title,
    const char *text_file
);


int load_web_pages(
    WebPage pages[]
);


#endif