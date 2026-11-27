#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "../include/crawler.h"
#include "../include/link_parser.h"
#include "../include/url_utils.h"
#include "../include/html_parser.h"
#include "../include/web_page.h"
#include "../include/index.h"

#define MAX_CRAWL_PAGES 100


/* =========================================
   CRAWL PAGE STRUCTURE
   ========================================= */

typedef struct
{
    char url[MAX_URL_LENGTH];

} CrawlPage;


CrawlPage crawl_queue[MAX_CRAWL_PAGES];

int queue_count = 0;
int current_position = 0;


/* =========================================
   GET DOMAIN FROM URL
   ========================================= */

void get_domain(
    const char *url,
    char *domain,
    int domain_size
)
{
    domain[0] = '\0';

    const char *start = url;


    /* Remove https:// */

    if (
        strncmp(
            start,
            "https://",
            8
        ) == 0
    )
    {
        start += 8;
    }


    /* Remove http:// */

    else if (
        strncmp(
            start,
            "http://",
            7
        ) == 0
    )
    {
        start += 7;
    }


    int i = 0;


    /* Copy only the domain */

    while (
        start[i] != '\0' &&
        start[i] != '/' &&
        start[i] != ':' &&
        start[i] != '?' &&
        start[i] != '#' &&
        i < domain_size - 1
    )
    {
        domain[i] = start[i];

        i++;
    }


    domain[i] = '\0';
}


/* =========================================
   CHECK SAME DOMAIN
   ========================================= */

int is_same_domain(
    const char *base_url,
    const char *url
)
{
    char base_domain[300];
    char url_domain[300];


    get_domain(
        base_url,
        base_domain,
        sizeof(base_domain)
    );


    get_domain(
        url,
        url_domain,
        sizeof(url_domain)
    );


    if (
        strcmp(
            base_domain,
            url_domain
        ) == 0
    )
    {
        return 1;
    }


    return 0;
}


/* =========================================
   CHECK URL ALREADY EXISTS
   ========================================= */

int url_exists(
    const char *url
)
{
    for (
        int i = 0;
        i < queue_count;
        i++
    )
    {
        if (
            strcmp(
                crawl_queue[i].url,
                url
            ) == 0
        )
        {
            return 1;
        }
    }


    return 0;
}


/* =========================================
   ADD URL TO QUEUE
   ========================================= */

void add_to_queue(
    const char *url
)
{
    if (
        queue_count >= MAX_CRAWL_PAGES
    )
    {
        return;
    }


    if (
        url_exists(url)
    )
    {
        return;
    }


    strcpy(
        crawl_queue[
            queue_count
        ].url,
        url
    );


    queue_count++;
}


/* =========================================
   DOWNLOAD WEBPAGE
   ========================================= */

int download_page(
    const char *url,
    int page_number
)
{
    char html_file[200];

    char command[800];


    /* Create filename */

    snprintf(
        html_file,
        sizeof(html_file),
        "pages/crawl%d.html",
        page_number
    );


    printf(
        "\nDownloading:\n%s\n",
        url
    );


    /* curl command */

    snprintf(
        command,
        sizeof(command),
        "curl.exe -L -s -f -o \"%s\" \"%s\"",
        html_file,
        url
    );


    int result =
        system(
            command
        );


    if (
        result != 0
    )
    {
        printf(
            "Download failed.\n"
        );

        return 0;
    }


    printf(
        "Downloaded: %s\n",
        html_file
    );


    return 1;
}


/* =========================================
   START CRAWLER
   ========================================= */

void start_crawler(
    const char *start_url,
    int max_pages
)
{
    /* Reset crawler */

    queue_count = 0;

    current_position = 0;


    /* Limit maximum pages */

    if (
        max_pages > MAX_CRAWL_PAGES
    )
    {
        max_pages =
            MAX_CRAWL_PAGES;
    }


    /* =====================================
       GET STARTING DOMAIN
       ===================================== */

    char start_domain[300];


    get_domain(
        start_url,
        start_domain,
        sizeof(start_domain)
    );


    /* =====================================
       ADD START URL
       ===================================== */

    add_to_queue(
        start_url
    );


    /* =====================================
       CRAWLER HEADER
       ===================================== */

    printf(
        "\n====================================\n"
    );

    printf(
        "       DOMAIN RESTRICTED CRAWLER\n"
    );

    printf(
        "====================================\n"
    );

    printf(
        "Starting URL  : %s\n",
        start_url
    );

    printf(
        "Allowed domain: %s\n",
        start_domain
    );

    printf(
        "Maximum pages : %d\n",
        max_pages
    );

    printf(
        "====================================\n"
    );


    /* =====================================
       PROCESS QUEUE
       ===================================== */

    while (
        current_position < queue_count &&
        current_position < max_pages
    )
    {
        const char *url =
            crawl_queue[
                current_position
            ].url;


        int page_number =
            current_position + 1;


        /* =================================
           PAGE INFORMATION
           ================================= */

        printf(
            "\n------------------------------------\n"
        );

        printf(
            "Page %d\n",
            page_number
        );

        printf(
            "URL: %s\n",
            url
        );

        printf(
            "------------------------------------\n"
        );


        /* =================================
           CREATE FILE NAMES
           ================================= */

        char html_file[200];

        char text_file[200];

        char title[200];


        snprintf(
            html_file,
            sizeof(html_file),
            "pages/crawl%d.html",
            page_number
        );


        snprintf(
            text_file,
            sizeof(text_file),
            "pages/crawl%d.txt",
            page_number
        );


        /* =================================
           DOWNLOAD PAGE
           ================================= */

        if (
            download_page(
                url,
                page_number
            ) == 0
        )
        {
            current_position++;

            continue;
        }


        /* =================================
           EXTRACT TEXT
           ================================= */

        printf(
            "Parsing HTML...\n"
        );


        extract_text(
            html_file,
            text_file
        );


        printf(
            "HTML parsing completed.\n"
        );


        printf(
            "Clean text saved to: %s\n",
            text_file
        );


        /* =================================
           EXTRACT TITLE
           ================================= */

        extract_title(
            html_file,
            title,
            sizeof(title)
        );


        printf(
            "Title: %s\n",
            title
        );


        /* =================================
           SAVE WEBPAGE INFORMATION
           ================================= */

        save_web_page(
            url,
            title,
            text_file
        );


        /* =================================
           EXTRACT LINKS
           ================================= */

        char links[
            MAX_LINKS
        ][
            MAX_URL_LENGTH
        ];


        int link_count =
            extract_links(
                html_file,
                links
            );


        printf(
            "\nLinks found: %d\n",
            link_count
        );


        /* =================================
           PROCESS EACH LINK
           ================================= */

        for (
            int i = 0;
            i < link_count;
            i++
        )
        {
            printf(
                "Found link: %s\n",
                links[i]
            );


            /* =============================
               NORMALIZE URL
               ============================= */

            char normalized_url[
                MAX_URL_LENGTH
            ];


            normalize_url(
                url,
                links[i],
                normalized_url,
                sizeof(normalized_url)
            );


            /* Ignore invalid links */

            if (
                normalized_url[0] == '\0'
            )
            {
                continue;
            }


            /* =============================
               DOMAIN RESTRICTION
               ============================= */

            if (
                !is_same_domain(
                    start_url,
                    normalized_url
                )
            )
            {
                printf(
                    "Ignored external domain: %s\n",
                    normalized_url
                );

                continue;
            }


            /* =============================
               ADD NEW URL
               ============================= */

            if (
                !url_exists(
                    normalized_url
                )
            )
            {
                printf(
                    "New same-domain URL: %s\n",
                    normalized_url
                );


                add_to_queue(
                    normalized_url
                );
            }
            else
            {
                printf(
                    "Already discovered: %s\n",
                    normalized_url
                );
            }
        }


        /* Move to next page */

        current_position++;
    }


    /* =====================================
       CRAWLING COMPLETED
       ===================================== */

    printf(
        "\n====================================\n"
    );

    printf(
        "Crawling completed.\n"
    );

    printf(
        "Allowed domain : %s\n",
        start_domain
    );

    printf(
        "URLs discovered: %d\n",
        queue_count
    );

    printf(
        "Pages processed : %d\n",
        current_position
    );

    printf(
        "====================================\n"
    );


    /* =====================================
       AUTOMATIC SEARCH INDEX
       ===================================== */

    printf(
        "\n====================================\n"
    );

    printf(
        "Building search index...\n"
    );


    build_index(
        "documents"
    );


    printf(
        "Search index updated.\n"
    );


    printf(
        "====================================\n"
    );
}