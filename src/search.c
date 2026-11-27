
#include <stdio.h>
#include <string.h>
#include <ctype.h>
#include <stdlib.h>
#include <math.h>

#include "../include/index.h"
#include "../include/web_page.h"

#define MAX_RESULTS 100
#define MAX_QUERY_WORDS 50
#define MAX_QUERY_LENGTH 500
#define TITLE_MATCH_BONUS 5.0
#define TERM_COVERAGE_BONUS 2.0
#define SNIPPET_LENGTH 160

typedef struct
{
    char document[100];
    double score;
    int matched_terms;
} SearchResult;


/* -----------------------------------------
   TEXT UTILITIES
   ----------------------------------------- */

void lowercase(char *text)
{
    for (int i = 0; text[i] != '\0'; i++)
    {
        text[i] = (char)tolower((unsigned char)text[i]);
    }
}


int contains_word(const char *text, const char *word)
{
    char copy[500];

    snprintf(copy, sizeof(copy), "%s", text);
    lowercase(copy);

    char word_copy[MAX_WORD_LENGTH];

    snprintf(
        word_copy,
        sizeof(word_copy),
        "%s",
        word
    );

    lowercase(word_copy);

    return strstr(copy, word_copy) != NULL;
}


/* -----------------------------------------
   DOCUMENT METADATA
   ----------------------------------------- */

const char *get_document_title(
    const char *document,
    WebPage pages[],
    int page_count)
{
    for (int i = 0; i < page_count; i++)
    {
        if (strcmp(pages[i].text_file, document) == 0)
        {
            return pages[i].title;
        }
    }

    return document;
}


/* -----------------------------------------
   DOCUMENT FILE PATH
   ----------------------------------------- */

void get_document_path(
    const char *document,
    char *path,
    size_t path_size)
{
    if (
        strchr(document, '/') != NULL ||
        strchr(document, '\\') != NULL
    )
    {
        snprintf(
            path,
            path_size,
            "%s",
            document
        );
    }
    else
    {
        snprintf(
            path,
            path_size,
            "documents/%s",
            document
        );
    }
}


/* -----------------------------------------
   IMPROVED SEARCH SNIPPETS
   ----------------------------------------- */

void make_snippet(
    const char *document,
    char query_words[][MAX_WORD_LENGTH],
    int query_count,
    char *snippet,
    size_t snippet_size)
{
    if (snippet_size == 0)
    {
        return;
    }

    snippet[0] = '\0';

    char path[300];

    get_document_path(
        document,
        path,
        sizeof(path)
    );

    FILE *file = fopen(path, "r");

    if (file == NULL)
    {
        snprintf(
            snippet,
            snippet_size,
            "Snippet unavailable."
        );

        return;
    }

    char text[10000];

    size_t length = fread(
        text,
        1,
        sizeof(text) - 1,
        file
    );

    text[length] = '\0';

    fclose(file);

    if (length == 0)
    {
        snprintf(
            snippet,
            snippet_size,
            "Snippet unavailable."
        );

        return;
    }

    /*
       Create a lowercase copy for matching.
       The original text remains unchanged.
    */

    char lower_text[10000];

    memcpy(
        lower_text,
        text,
        length + 1
    );

    lowercase(lower_text);

    char *match = NULL;

    /*
       Find the first query term present
       in the document.
    */

    for (int i = 0; i < query_count; i++)
    {
        char word[MAX_WORD_LENGTH];

        snprintf(
            word,
            sizeof(word),
            "%s",
            query_words[i]
        );

        lowercase(word);

        if (word[0] == '\0')
        {
            continue;
        }

        match = strstr(
            lower_text,
            word
        );

        if (match != NULL)
        {
            break;
        }
    }

    /*
       If a match occurs far into the document,
       start approximately 60 characters before it.
    */

    size_t start = 0;

    if (match != NULL)
    {
        size_t match_position =
            (size_t)(match - lower_text);

        if (match_position > 60)
        {
            start = match_position - 60;
        }
    }

    /*
       Avoid beginning in the middle of a word.
    */

    if (start > 0)
    {
        while (
            start < length &&
            !isspace((unsigned char)text[start])
        )
        {
            start++;
        }

        while (
            start < length &&
            isspace((unsigned char)text[start])
        )
        {
            start++;
        }
    }

    if (start >= length)
    {
        start = 0;
    }

    size_t available = length - start;
    size_t copy_length = available;

    if (copy_length > SNIPPET_LENGTH)
    {
        copy_length = SNIPPET_LENGTH;
    }

    /*
       If the snippet would end in the middle
       of a word, shorten it to a word boundary.
    */

    if (copy_length < available)
    {
        while (
            copy_length > 0 &&
            !isspace(
                (unsigned char)text[start + copy_length - 1]
            )
        )
        {
            copy_length--;
        }
    }

    size_t out = 0;

    /*
       Show an ellipsis when earlier text
       was skipped.
    */

    if (start > 0)
    {
        const char *ellipsis = "...";

        for (
            int i = 0;
            i < 3 && out + 1 < snippet_size;
            i++
        )
        {
            snippet[out++] = ellipsis[i];
        }

        if (out + 1 < snippet_size)
        {
            snippet[out++] = ' ';
        }
    }

    /*
       Copy text while replacing line breaks
       and repeated whitespace with spaces.
    */

    int previous_was_space = 1;

    for (
        size_t i = 0;
        i < copy_length && out + 1 < snippet_size;
        i++
    )
    {
        unsigned char ch =
            (unsigned char)text[start + i];

        if (isspace(ch))
        {
            if (!previous_was_space)
            {
                snippet[out++] = ' ';
                previous_was_space = 1;
            }
        }
        else
        {
            snippet[out++] = (char)ch;
            previous_was_space = 0;
        }
    }

    /*
       Remove trailing spaces.
    */

    while (
        out > 0 &&
        snippet[out - 1] == ' '
    )
    {
        out--;
    }

    snippet[out] = '\0';

    /*
       Add an ending ellipsis when more text remains.
    */

    if (
        start + copy_length < length &&
        out + 3 < snippet_size
    )
    {
        strcat(snippet, "...");
    }
}


/* -----------------------------------------
   SEARCH FUNCTION
   ----------------------------------------- */

void search(const char *query)
{
    char query_copy[MAX_QUERY_LENGTH];

    char query_words[
        MAX_QUERY_WORDS
    ][
        MAX_WORD_LENGTH
    ];

    int query_count = 0;

    snprintf(
        query_copy,
        sizeof(query_copy),
        "%s",
        query
    );

    /*
       Split the query into words and remove
       duplicate terms.
    */

    char *token = strtok(
        query_copy,
        " \t\r\n"
    );

    while (
        token != NULL &&
        query_count < MAX_QUERY_WORDS
    )
    {
        char word[MAX_WORD_LENGTH];

        snprintf(
            word,
            sizeof(word),
            "%s",
            token
        );

        lowercase(word);

        int duplicate = 0;

        for (int i = 0; i < query_count; i++)
        {
            if (
                strcmp(
                    query_words[i],
                    word
                ) == 0
            )
            {
                duplicate = 1;
                break;
            }
        }

        if (!duplicate)
        {
            snprintf(
                query_words[query_count],
                MAX_WORD_LENGTH,
                "%s",
                word
            );

            query_count++;
        }

        token = strtok(
            NULL,
            " \t\r\n"
        );
    }

    if (query_count == 0)
    {
        printf(
            "Please enter a search query.\n"
        );

        return;
    }

    /*
       Load webpage metadata.
    */

    WebPage pages[MAX_PAGES];

    int page_count = load_web_pages(pages);

    /*
       Prepare search results.
    */

    SearchResult results[MAX_RESULTS];

    int result_count = 0;

    int total_documents = 3 + page_count;

    /*
       Search the index for each query word.
    */

    for (int q = 0; q < query_count; q++)
    {
        for (
            int i = 0;
            i < get_index_size();
            i++
        )
        {
            IndexEntry *entry =
                get_index_entry(i);

            if (
                strcmp(
                    entry->word,
                    query_words[q]
                ) != 0
            )
            {
                continue;
            }

            int document_frequency =
                entry->document_count;

            double idf = 1.0 + log(
                (double)(total_documents + 1) /
                (double)(document_frequency + 1)
            );

            /*
               Process documents containing
               this query term.
            */

            for (
                int d = 0;
                d < entry->document_count;
                d++
            )
            {
                DocumentInfo *info =
                    &entry->documents[d];

                int result_index = -1;

                /*
                   Check whether this document
                   is already in the results.
                */

                for (
                    int r = 0;
                    r < result_count;
                    r++
                )
                {
                    if (
                        strcmp(
                            results[r].document,
                            info->document
                        ) == 0
                    )
                    {
                        result_index = r;
                        break;
                    }
                }

                /*
                   Add a new result if necessary.
                */

                if (result_index == -1)
                {
                    if (result_count >= MAX_RESULTS)
                    {
                        continue;
                    }

                    result_index = result_count++;

                    snprintf(
                        results[result_index].document,
                        sizeof(
                            results[result_index].document
                        ),
                        "%s",
                        info->document
                    );

                    results[result_index].score = 0.0;

                    results[result_index].matched_terms = 0;
                }

                /*
                   Score based on frequency and IDF.
                */

                results[result_index].score +=
                    info->frequency * idf;

                results[result_index].matched_terms++;

                /*
                   Reward matches in the title.
                */

                const char *title =
                    get_document_title(
                        info->document,
                        pages,
                        page_count
                    );

                if (
                    contains_word(
                        title,
                        query_words[q]
                    )
                )
                {
                    results[result_index].score +=
                        TITLE_MATCH_BONUS;
                }

                /*
                   Preserve the existing term bonus.
                */

                results[result_index].score +=
                    TERM_COVERAGE_BONUS;
            }
        }
    }

    /*
       Handle searches with no results.
    */

    if (result_count == 0)
    {
        printf(
            "\n========== SEARCH RESULTS ==========\n"
        );

        printf(
            "No results found.\n"
        );

        printf(
            "====================================\n"
        );

        return;
    }

    /*
       Sort results by descending score.
    */

    for (
        int i = 0;
        i < result_count - 1;
        i++
    )
    {
        for (
            int j = i + 1;
            j < result_count;
            j++
        )
        {
            if (
                results[j].score >
                results[i].score
            )
            {
                SearchResult temp = results[i];

                results[i] = results[j];

                results[j] = temp;
            }
        }
    }

    /*
       Display search results.
    */

    printf(
        "\n========== SEARCH RESULTS ==========\n\n"
    );

    for (
        int i = 0;
        i < result_count;
        i++
    )
    {
        const char *title =
            get_document_title(
                results[i].document,
                pages,
                page_count
            );

        printf(
            "%d. %s\n",
            i + 1,
            title
        );

        /*
           Display the webpage URL when available.
        */

        for (
            int p = 0;
            p < page_count;
            p++
        )
        {
            if (
                strcmp(
                    pages[p].text_file,
                    results[i].document
                ) == 0
            )
            {
                printf(
                    "   %s\n",
                    pages[p].url
                );

                break;
            }
        }

        /*
           Generate and print the snippet.
        */

        char snippet[SNIPPET_LENGTH + 20];

        make_snippet(
            results[i].document,
            query_words,
            query_count,
            snippet,
            sizeof(snippet)
        );

        printf(
            "   Snippet: %s\n",
            snippet
        );

        printf(
            "   Score: %.2f\n\n",
            results[i].score
        );
    }

    printf(
        "====================================\n"
    );
}
