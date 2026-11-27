#include <stdio.h>

#include "../include/link_parser.h"


int main()
{
    char links[MAX_LINKS][MAX_URL_LENGTH];


    int count =
        extract_links(
            "pages/crawl1.html",
            links
        );


    printf(
        "====================================\n"
    );

    printf(
        "          EXTRACTED LINKS\n"
    );

    printf(
        "====================================\n\n"
    );


    printf(
        "Number of links: %d\n\n",
        count
    );


    for (
        int i = 0;
        i < count;
        i++
    )
    {
        printf(
            "%d. %s\n",
            i + 1,
            links[i]
        );
    }


    return 0;
}