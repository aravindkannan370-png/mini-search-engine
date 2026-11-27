#include <stdio.h>
#include <string.h>

#include "../include/index.h"
#include "../include/search.h"


int main()
{
    char query[500];


    printf(
        "====================================\n"
    );

    printf(
        "       MINI SEARCH ENGINE\n"
    );

    printf(
        "====================================\n\n"
    );


    /*
        Build search index.
    */
    printf(
        "Building search index...\n\n"
    );


    build_index(
        "documents"
    );


    printf(
        "\nIndexing completed.\n"
    );


    printf(
        "\nEnter search query: "
    );


    while (
        fgets(
            query,
            sizeof(query),
            stdin
        ) != NULL
    )
    {
        /*
            Remove newline.
        */
        query[
            strcspn(
                query,
                "\r\n"
            )
        ] = '\0';


        if (
            strlen(query) == 0
        )
        {
            printf(
                "Please enter a search query.\n"
            );
        }
        else
        {
            search(
                query
            );
        }


        printf(
            "\nEnter search query: "
        );
    }


    return 0;
}