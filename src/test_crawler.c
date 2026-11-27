#include <stdio.h>

#include "../include/crawler.h"


int main()
{
    char url[500];


    printf(
        "====================================\n"
    );

    printf(
        "          MINI WEB CRAWLER\n"
    );

    printf(
        "====================================\n\n"
    );


    printf(
        "Enter starting URL: "
    );


    if (
        fgets(
            url,
            sizeof(url),
            stdin
        ) == NULL
    )
    {
        return 1;
    }


    /*
        Remove newline.
    */
    for (
        int i = 0;
        url[i] != '\0';
        i++
    )
    {
        if (
            url[i] == '\n' ||
            url[i] == '\r'
        )
        {
            url[i] = '\0';

            break;
        }
    }


    start_crawler(
        url,
        5
    );


    return 0;
}